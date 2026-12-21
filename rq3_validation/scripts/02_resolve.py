# -*- coding: utf-8 -*-
"""S2 解析：克隆 → 校验锚点 → 判定路径是否存在 → 生成候选。

确定性部分，不含 LLM。每条引用产出一行：
    path_exists / missing / anchor_missing / repo_missing / clone_failed

对 missing 的引用生成候选（供 S3 的 LLM 判读）：
    basename  同名文件出现在其他目录
    stem      同名不同扩展
    keyword   任务原文反引号内的标识符命中
    moved     文件曾存在、后被移动/删除（取删除提交的父版本 blob 反查）
    later     文件在锚点之后才被创建（勾选超前于代码 → G6）

用法
    python 02_resolve.py --tier pilot [--workers 4] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

import common as C

GIT_TIMEOUT = 300
MAX_CAND = 24


def run(args: list[str], cwd: str | None = None, timeout: int = 300) -> tuple[int, str, str]:
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as e:                                  # noqa: BLE001
        return 1, "", str(e)


def norm_path(p: str) -> str:
    p = str(p).strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def ensure_repo(repo: str) -> tuple[str, str]:
    """返回 (状态, 目录)。状态 ∈ ok / clone_failed / cached。"""
    dest = os.path.join(C.REPOS, C.repo_slug(repo))
    if os.path.isdir(os.path.join(dest, ".git")) or os.path.isfile(os.path.join(dest, "HEAD")):
        return "cached", dest
    url = f"https://github.com/{repo}.git"
    rc, _, err = run(["git", "clone", "--filter=blob:none", "--no-checkout", "--quiet", url, dest],
                     timeout=GIT_TIMEOUT)
    if rc != 0:
        # 退一步：完整克隆（部分服务器不支持 filter）
        rc2, _, err2 = run(["git", "clone", "--no-checkout", "--quiet", url, dest],
                           timeout=GIT_TIMEOUT)
        if rc2 != 0:
            return "clone_failed:" + (err or err2).strip().splitlines()[-1][:160], dest
    return "ok", dest


def get_tree(dest: str, sha: str) -> dict[str, str]:
    """path -> blob_sha。带缓存。"""
    cache = os.path.join(dest, f".tree_{sha[:12]}.tsv")
    if os.path.isfile(cache):
        out = {}
        with open(cache, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line:
                    continue
                h, p = line.split("\t", 1)
                out[p] = h
        return out
    rc, so, se = run(["git", "ls-tree", "-r", "-z", sha], cwd=dest, timeout=GIT_TIMEOUT)
    if rc != 0:
        raise RuntimeError("ls-tree:" + se[:200])
    tree = {}
    for rec in so.split("\0"):
        if not rec:
            continue
        meta, _, path = rec.partition("\t")
        parts = meta.split()
        if len(parts) >= 3:
            tree[path] = parts[2]
    with open(cache, "w", encoding="utf-8") as f:
        for p, h in tree.items():
            f.write(f"{h}\t{p}\n")
    return tree


def blob_text(dest: str, sha: str, path: str, max_bytes: int = 12000) -> str:
    rc, so, _ = run(["git", "show", f"{sha}:{path}"], cwd=dest, timeout=120)
    if rc != 0:
        return ""
    b = so.encode("utf-8", "replace")[:max_bytes]
    try:
        return b.decode("utf-8")
    except Exception:                                       # noqa: BLE001
        return ""


def file_size(dest: str, sha: str, path: str) -> int:
    rc, so, _ = run(["git", "cat-file", "-s", f"{sha}:{path}"], cwd=dest, timeout=60)
    try:
        return int(so.strip()) if rc == 0 else -1
    except ValueError:
        return -1


def glob_to_regex(pat: str) -> re.Pattern:
    """把含通配符的引用路径转成正则（整串匹配）。"""
    out, i = [], 0
    while i < len(pat):
        ch = pat[i]
        if ch == "*":
            if pat[i:i + 2] == "**":
                out.append(".*")
                i += 2
                continue
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        elif ch in "{}":
            out.append("(?:")
        elif ch == ",":
            out.append("|")
        elif ch == "]" or ch == "[":
            out.append("")
        else:
            out.append(re.escape(ch))
        i += 1
    try:
        return re.compile("^" + "".join(out) + "$")
    except re.error:
        return re.compile("^" + re.escape(pat) + "$")


def resolve_one(dest: str, sha: str, tree: dict[str, str], code_path: str,
                task_text: str) -> dict:
    cp = norm_path(code_path)
    out = {"path_exists": 0, "candidates": [], "first_add": "", "added_after": 0,
           "matched_blob": "", "bytes": -1}
    if cp in tree:
        out["path_exists"] = 1
        out["bytes"] = file_size(dest, sha, cp)
        return out

    base = C.basename(cp)
    st = C.stem(cp)
    cands, seen = [], set()

    def add(path, kind):
        if path in seen or len(cands) >= MAX_CAND:
            return
        seen.add(path)
        cands.append({"path": path, "match": kind})

    # 通配引用：按正则匹配整棵树的路径
    if C.is_glob(base):
        rx = glob_to_regex(cp)
        for p in tree:
            if rx.match(p):
                add(p, "glob")
        if cands:
            out["candidates"] = cands
            return out

    # 同名文件（任意目录）
    for p in tree:
        if C.basename(p) == base:
            add(p, "basename")
    # 同名不同扩展
    if len(cands) < MAX_CAND:
        for p in tree:
            if C.stem(p) == st and C.basename(p) != base:
                add(p, "stem")
    # 任务原文关键词
    for tok in C.keyword_tokens(task_text):
        if len(cands) >= MAX_CAND:
            break
        tb = re.sub(r"[`*?{}\[\]]", "", tok).rstrip("/").rsplit("/", 1)[-1]
        if len(tb) < 4:
            continue
        for p in tree:
            if tb.lower() in p.lower():
                add(p, "keyword")

    out["candidates"] = cands

    # 之后才创建的？（勾选超前）
    rc, so, _ = run(["git", "log", "--reverse", "--diff-filter=A", "--format=%H",
                     "-n", "1", sha, "--", cp], cwd=dest, timeout=60)
    first_add = so.strip().splitlines()[0] if (rc == 0 and so.strip()) else ""
    if first_add:
        rc2, _, _ = run(["git", "merge-base", "--is-ancestor", first_add, sha], cwd=dest, timeout=60)
        out["first_add"] = first_add
        out["added_after"] = 0 if rc2 == 0 else 1

    # 曾存在后被移动/删除：用删除提交的父版本 blob 反查 anchor 树
    rc, so, _ = run(["git", "log", "--diff-filter=D", "--format=%H", "-n", "1", sha, "--", cp],
                    cwd=dest, timeout=60)
    if rc == 0 and so.strip():
        dsha = so.strip().splitlines()[0]
        rc2, so2, _ = run(["git", "rev-parse", f"{dsha}^:{cp}"], cwd=dest, timeout=60)
        if rc2 == 0 and so2.strip():
            blob = so2.strip()
            out["matched_blob"] = blob
            for p, h in tree.items():
                if h == blob:
                    add(p, "moved")
                    break
    return out


def worker(repo: str, refs: pd.DataFrame) -> list[dict]:
    recs = []
    status, dest = ensure_repo(repo)
    if not status.startswith(("ok", "cached")):
        for _, r in refs.iterrows():
            recs.append({"sample_id": r.sample_id, "repo_name": repo, "code_path": r.code_path,
                         "status": "clone_failed", "detail": status[:200],
                         "path_exists": 0, "candidates": "[]", "first_add": "",
                         "added_after": 0, "matched_blob": "", "bytes": -1, "tree_n": 0})
        return recs

    shas = refs.anchor_sha.unique()
    trees, tree_ok = {}, {}
    for sha in shas:
        rc, so, se = run(["git", "rev-parse", "--verify", f"{sha}^{{commit}}"], cwd=dest, timeout=120)
        if rc != 0:
            rc2, _, _ = run(["git", "fetch", "--quiet", "origin", sha], cwd=dest, timeout=GIT_TIMEOUT)
            rc3, _, _ = run(["git", "rev-parse", "--verify", f"{sha}^{{commit}}"], cwd=dest, timeout=120)
            if rc3 != 0:
                tree_ok[sha] = "anchor_missing"
                continue
        try:
            trees[sha] = get_tree(dest, sha)
            tree_ok[sha] = "ok"
        except RuntimeError as e:
            tree_ok[sha] = "tree_failed:" + str(e)[:120]

    for _, r in refs.iterrows():
        sha = r.anchor_sha
        if tree_ok.get(sha) != "ok":
            recs.append({"sample_id": r.sample_id, "repo_name": repo, "code_path": r.code_path,
                         "status": tree_ok.get(sha, "anchor_missing"), "detail": "",
                         "path_exists": 0, "candidates": "[]", "first_add": "",
                         "added_after": 0, "matched_blob": "", "bytes": -1, "tree_n": 0})
            continue
        tree = trees[sha]
        d = resolve_one(dest, sha, tree, r.code_path, r.task_text)
        recs.append({
            "sample_id": r.sample_id, "repo_name": repo, "code_path": r.code_path,
            "status": "path_exists" if d["path_exists"] else "missing",
            "detail": "",
            "path_exists": d["path_exists"],
            "candidates": json.dumps(d["candidates"], ensure_ascii=False),
            "first_add": d["first_add"], "added_after": d["added_after"],
            "matched_blob": d["matched_blob"], "bytes": d["bytes"],
            "tree_n": len(tree),
        })
    return recs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["pilot", "main", "spread", "paper"], default="pilot")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="只跑前 N 个仓库（冒烟测试）")
    a = ap.parse_args()

    sample = pd.read_csv(os.path.join(C.DATA, f"sample_{a.tier}.csv"))
    sample["task_text"] = sample.task_text.fillna("")
    groups = list(sample.groupby("repo_name"))
    if a.limit:
        groups = groups[: a.limit]
    print(f"[{a.tier}] 仓库 {len(groups)} 个 / 引用 {sum(len(g) for _, g in groups)} 条 "
          f"/ workers={a.workers}", flush=True)

    recs, done = [], 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(worker, repo, g): repo for repo, g in groups}
        for f in as_completed(futs):
            repo = futs[f]
            try:
                recs.extend(f.result())
            except Exception as e:                          # noqa: BLE001
                print(f"  !! {repo}: {e}", flush=True)
                for _, r in sample[sample.repo_name == repo].iterrows():
                    recs.append({"sample_id": r.sample_id, "repo_name": repo,
                                 "code_path": r.code_path, "status": "worker_error",
                                 "detail": str(e)[:200], "path_exists": 0,
                                 "candidates": "[]", "first_add": "", "added_after": 0,
                                 "matched_blob": "", "bytes": -1, "tree_n": 0})
            done += 1
            print(f"  [{done}/{len(groups)}] {repo}", flush=True)

    df = pd.DataFrame(recs)
    out = os.path.join(C.DATA, f"resolve_{a.tier}.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")

    print("\n=== status ===")
    print(df.status.value_counts().to_string())
    print("\n=== path_exists by part ===")
    m = sample[["sample_id", "part"]].merge(df[["sample_id", "path_exists"]], on="sample_id", how="left")
    print(pd.crosstab(m.part, m.path_exists).to_string())
    print(f"\n-> {out}")


if __name__ == "__main__":
    main()


