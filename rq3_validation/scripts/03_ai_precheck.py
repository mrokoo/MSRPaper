# -*- coding: utf-8 -*-
"""S3 AI 预检：生成盲法任务包 → 收集判定 → 机器校验证据。

三种模式
    --mode bundle   为每条引用生成一份上下文包（不含任何"已被标为异常"的暗示）
    --mode merge    读入人工/模型填好的判定表，校验证据后并入主表
    --mode dump     打印某条引用的完整上下文（供人工判读或调试）

证据校验（防幻觉，硬性）
    verdict 声称"存在" → evidence_path 必须在该引用的候选集合里（或等于原路径）
    evidence_quote 必须真的出现在该 commit 的该文件中（空白归一后逐字比对）
    校验不过 → 降级为 not_found，并标 evidence_rejected=1
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

import pandas as pd

import common as C

VERDICTS = [
    "implemented_here",      # 原路径存在，且内容确实实现了任务
    "implemented_elsewhere",  # 原路径不存在，但别处有实现
    "stub_only",             # 路径存在，但只有 TODO/占位/空壳
    "unrelated_existing",    # 路径存在，但内容与任务无关
    "not_found",             # 找不到任何实现
    "not_a_path",            # 引用本身不是代码路径（通配/模板/库名/扩展名）
    "implemented_later",     # 锚点之后才被创建
    "deletion_task",         # 任务本身就是删除/重命名/移动该路径 → 不存在是完成态
    "unverifiable",          # 仓库/锚点不可达
]

MAX_FILES = 8
MAX_LINES = 60
MAX_CHARS = 24000


# ---------------------------------------------------------------- git 辅助
def run(args, cwd=None, timeout=120):
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    except Exception as e:                                   # noqa: BLE001
        return 1, "", str(e)


def norm_path(p):
    p = str(p).strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def repo_dir(repo):
    return os.path.join(C.REPOS, C.repo_slug(repo))


def show(dest, sha, path, max_lines=MAX_LINES):
    rc, so, _ = run(["git", "show", f"{sha}:{path}"], cwd=dest)
    if rc != 0:
        return None
    lines = so.splitlines()
    head = "\n".join(lines[:max_lines])
    if len(lines) > max_lines:
        head += f"\n... [{len(lines) - max_lines} more lines]"
    return head[:8000]


# ---------------------------------------------------------------- bundle
def build_bundle(row, rs) -> dict:
    """row: sample 行；rs: resolve 行。返回结构化上下文（盲法）。

    注意：CSV 读进来全是字符串，必须按字符串比较，不能用 == 1。
    """
    repo, sha = row["repo_name"], row["anchor_sha"]
    dest = repo_dir(repo)
    cands = json.loads(rs["candidates"]) if rs.get("candidates") else []
    code_path = norm_path(row["code_path"])
    exact = str(rs.get("path_exists", "")).strip() == "1"

    files = []
    if exact:
        body = show(dest, sha, code_path)
        if body is not None:
            files.append({"path": code_path, "role": "cited", "head": body})

    for c in cands:
        if len(files) >= MAX_FILES or sum(len(f["head"]) for f in files) > MAX_CHARS:
            break
        body = show(dest, sha, c["path"])
        if body is not None:
            files.append({"path": c["path"], "role": c.get("match", "candidate"), "head": body})

    return {
        "sample_id": row["sample_id"],
        "repo_name": repo,
        "anchor_sha": sha,
        "tree_n": int(float(rs.get("tree_n") or 0)),
        "code_path": code_path,
        "task_text": row.get("task_text", ""),
        "exact_path_exists": exact,
        "added_after_anchor": str(rs.get("added_after", "")).strip() == "1",
        "n_candidates": len(cands),
        "candidate_paths": [c["path"] for c in cands],
        "files": files,
    }


PROMPT_TMPL = """# Repository audit — {sample_id}

You are auditing a public software repository. Your job is to decide whether a
described task has an implementation in the repository **at a specific commit**.

## Repository
- name: {repo_name}
- commit: {anchor_sha}
- files at this commit: {tree_n}

## The task, exactly as written in the project's task list
```
{task_text}
```

## The path this task cites
```
{code_path}
```
Exact path present at this commit: **{exists}**

## Files that may be relevant
{files_block}

{suspicious_note}

## Question
Does an implementation of the task above exist in this repository at commit
{anchor_sha}? It may legitimately be at a *different* path than the one cited.

Answer with **only** a JSON object, no prose:

{{
  "verdict": one of {verdicts},
  "evidence_path": "path of the file that proves it, or null",
  "evidence_quote": "1-3 consecutive lines copied verbatim from that file, or null",
  "note": "<= 2 sentences"
}}

Rules:
- `evidence_quote` must be copied **verbatim** from the file content shown above.
  It will be machine-checked against the file; invented quotes are rejected.
- If no file in the repository implements the task, use `not_found` and null evidence.
- If the cited path is not a real code path (a glob, a template placeholder like
  {{id}}, a library name, or a bare extension), use `not_a_path`.
"""


def render_prompt(b: dict) -> str:
    if b["files"]:
        blocks = []
        for f in b["files"]:
            blocks.append(f"### `{f['path']}`  ({f['role']})\n```\n{f['head']}\n```")
        files_block = "\n\n".join(blocks)
    else:
        files_block = "_(no candidate file found in the tree at this commit)_"

    note = ""
    if b["added_after_anchor"]:
        note = ("Note: the cited path was created at a commit **after** the audited "
                "commit, and is absent at the audited commit.")
    elif not b["files"] and not b["exact_path_exists"]:
        note = ("Note: no file in the tree at this commit shares the basename of the "
                "cited path, and no further candidate was found.")

    return PROMPT_TMPL.format(
        sample_id=b["sample_id"], repo_name=b["repo_name"],
        anchor_sha=b["anchor_sha"], tree_n=b["tree_n"],
        task_text=b["task_text"] or "(not recovered)",
        code_path=b["code_path"],
        exists="yes" if b["exact_path_exists"] else "no",
        files_block=files_block,
        suspicious_note=note,
        verdicts=" | ".join(VERDICTS),
    )


# ---------------------------------------------------------------- validate
def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def validate_evidence(b: dict, verdict: str, evidence_path: str, quote: str) -> tuple[str, str, str]:
    """返回 (最终 verdict, 是否被驳回, 原因)。"""
    claims_present = verdict in ("implemented_here", "implemented_elsewhere", "stub_only",
                                 "unrelated_existing")
    if not claims_present:
        return verdict, "0", ""

    if not evidence_path:
        return "not_found", "1", "missing evidence_path"

    ep = norm_path(evidence_path)
    allowed = set(b["candidate_paths"]) | ({norm_path(b["code_path"])} if b["exact_path_exists"] else set())
    if ep not in allowed:
        return "not_found", "1", f"evidence_path not among candidates: {ep}"

    if not quote:
        return "not_found", "1", "missing evidence_quote"

    dest = repo_dir(b["repo_name"])
    rc, so, _ = run(["git", "show", f"{b['anchor_sha']}:{ep}"], cwd=dest)
    if rc != 0:
        return "not_found", "1", f"cannot read {ep} at anchor"

    if _norm_ws(quote) not in _norm_ws(so):
        return "not_found", "1", "evidence_quote not found verbatim in file"
    return verdict, "0", ""


# ---------------------------------------------------------------- modes
def mode_bundle(tier: str, repo_filter: str = "", limit: int = 0) -> None:
    s = pd.read_csv(os.path.join(C.DATA, f"sample_{tier}.csv"), dtype=str).fillna("")
    r = pd.read_csv(os.path.join(C.DATA, f"resolve_{tier}.csv"), dtype=str).fillna("")
    r = r.set_index("sample_id")
    if repo_filter:
        s = s[s.repo_name.str.contains(repo_filter, case=False, regex=False)]
    outdir = os.path.join(C.TRANS, tier)
    os.makedirs(outdir, exist_ok=True)

    n_ok = 0
    for _, row in s.iterrows():
        sid = row["sample_id"]
        if sid not in r.index:
            continue
        rs = r.loc[sid]
        if rs["status"] in ("clone_failed", "anchor_missing", "worker_error") or \
           str(rs["status"]).startswith(("clone_failed", "tree_failed")):
            continue
        b = build_bundle(row.to_dict(), rs.to_dict())
        with open(os.path.join(outdir, f"{sid}.prompt.md"), "w", encoding="utf-8") as f:
            f.write(render_prompt(b))
        with open(os.path.join(outdir, f"{sid}.context.json"), "w", encoding="utf-8") as f:
            json.dump(b, f, ensure_ascii=False, indent=2)
        n_ok += 1
        if limit and n_ok >= limit:
            break
    print(f"[bundle] {n_ok} 份任务包 -> {outdir}")


def mode_dump(tier: str, sid: str) -> None:
    ctx = os.path.join(C.TRANS, tier, f"{sid}.context.json")
    if os.path.isfile(ctx):
        print(open(ctx, encoding="utf-8").read()[:12000])
    else:
        print("no context; run --mode bundle first")
    pm = os.path.join(C.TRANS, tier, f"{sid}.prompt.md")
    if os.path.isfile(pm):
        print("\n===== PROMPT =====\n")
        print(open(pm, encoding="utf-8").read())


def mode_merge(tier: str) -> None:
    s = pd.read_csv(os.path.join(C.DATA, f"sample_{tier}.csv"), dtype=str).fillna("")
    src = os.path.join(C.ANN, f"ai_verdicts_{tier}.csv")
    if not os.path.isfile(src):
        print(f"缺少 {src}")
        return
    v = pd.read_csv(src, dtype=str).fillna("")
    v = v.set_index("sample_id")

    n_done = n_rej = 0
    for i, row in s.iterrows():
        sid = row["sample_id"]
        if sid not in v.index:
            continue
        vv = v.loc[sid]
        ctx_p = os.path.join(C.TRANS, tier, f"{sid}.context.json")
        if not os.path.isfile(ctx_p):
            continue
        b = json.load(open(ctx_p, encoding="utf-8"))

        verdict = str(vv.get("ai_verdict", "")).strip()
        if verdict not in VERDICTS:
            continue
        final, rejected, why = validate_evidence(b, verdict,
                                                 str(vv.get("ai_evidence_path", "")),
                                                 str(vv.get("ai_evidence_quote", "")))
        s.at[i, "ai_verdict"] = final
        s.at[i, "ai_evidence_path"] = str(vv.get("ai_evidence_path", ""))
        s.at[i, "ai_evidence_quote"] = str(vv.get("ai_evidence_quote", ""))[:500]
        s.at[i, "ai_evidence_valid"] = "0" if rejected == "1" else "1"
        s.at[i, "ai_note"] = (str(vv.get("ai_note", ""))[:300] +
                              (f" [REJECTED: {why}]" if rejected == "1" else ""))
        n_done += 1
        n_rej += int(rejected == "1")

    s.to_csv(os.path.join(C.DATA, f"sample_{tier}.csv"), index=False, encoding="utf-8-sig")
    print(f"[merge] 并入 {n_done} 条判定，其中证据被驳回 {n_rej} 条")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["bundle", "merge", "dump"], default="bundle")
    ap.add_argument("--tier", choices=["pilot", "main", "spread", "paper"], default="pilot")
    ap.add_argument("--id", default="")
    ap.add_argument("--repo", default="", help="只处理名字包含该子串的仓库（按需生成，推荐）")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    if a.mode == "bundle":
        mode_bundle(a.tier, a.repo, a.limit)
    elif a.mode == "merge":
        mode_merge(a.tier)
    else:
        mode_dump(a.tier, a.id)


if __name__ == "__main__":
    main()


