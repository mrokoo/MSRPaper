# -*- coding: utf-8 -*-
"""S10 判读：先用确定性规则判掉机械情形，只把真正需要读代码的留给人/模型。

规则来源（都经数据验证，见 FINDINGS §2）
    R1 发布方的兜底 = 「同名」。实测 284/284 条 ghost 引用在全树**无同名文件**。
       因此 G3（裸名未解析）在发布标签下不可能发生，v1.2 已删除该类。
    R2 发布方不展开通配符/模板占位 → 通配命中真实文件是真假阳性（G9）。
    R3 删除/重命名类任务，目标不存在即完成（G8）。需精确匹配「动词 + 该路径」，
       避免把 "Create X after deleting Y" 误判。

输出
    annotation/verdicts_<tier>_rule.csv   规则已判的
    transcripts/<tier>/DIGEST.md          需要人工读的（候选文件 + 文件头）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess

import pandas as pd

import common as C

VERB_NEAR = re.compile(
    r"(delete|remove|rename|move|drop|deprecate|删除|移除|删掉|重命名|改名|迁移)", re.I)
RENAME_SRC = re.compile(r"rename\s+`?([^`\n]+?)`?\s+(?:to|into|as)\s+`?([^`\n]+?)`?", re.I)


def sh(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def truthy(x) -> bool:
    """CSV 里布尔列可能是 "1"/"0"、"True"/"False"、True/False —— 统一判断。"""
    return str(x).strip().lower() in ("1", "true", "t", "yes", "y")


def head(repo, sha, path, n=8):
    d = os.path.join(C.REPOS, C.repo_slug(repo))
    rc, so = sh(["git", "show", f"{sha}:{path}"], d)
    if rc != 0:
        return None
    return "\n".join(so.splitlines()[:n])


def is_delete_task(task_text: str, code_path: str) -> bool:
    """该行是否在要求删除/重命名「这条路径本身」。"""
    txt = str(task_text)
    base = C.basename(code_path)
    if not base:
        return False
    # 重命名：只有当被引用的是「源」时才算删除类
    for src, dst in RENAME_SRC.findall(txt):
        if C.basename(src.strip()) == base and C.basename(dst.strip()) != base:
            return True
        if C.basename(dst.strip()) == base:
            return False          # 引用的目标是重命名后的新路径 → 应当存在
    # 删除/移除：动词与文件名在同一行且距离近
    for m in VERB_NEAR.finditer(txt):
        lo, hi = m.end(), min(len(txt), m.end() + 60)
        if base.lower() in txt[lo:hi].lower():
            return True
    return False


TOKEN_RE = re.compile(r"`([^`]{3,80})`")


def task_tokens(task_text: str, code_path: str) -> list[str]:
    """任务原文里可用于核对文件内容是否相关的标识符。"""
    cp_base = C.basename(code_path)
    out = []
    for t in TOKEN_RE.findall(str(task_text)):
        t = t.strip()
        if len(t) < 4 or C.basename(t) == cp_base:
            continue
        if re.search(r"[/\\]", t) and C.stem(t) == C.stem(code_path):
            continue
        if not re.search(r"[A-Za-z_]", t):
            continue
        out.append(t)
    # 去重、保序
    seen, uniq = set(), []
    for t in out:
        if t.lower() not in seen:
            seen.add(t.lower())
            uniq.append(t)
    return uniq[:8]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="paper")
    a = ap.parse_args()

    s = pd.read_csv(os.path.join(C.DATA, f"sample_{a.tier}.csv"), dtype=str).fillna("")
    r = pd.read_csv(os.path.join(C.DATA, f"resolve_{a.tier}.csv"), dtype=str).fillna("")
    m = s.merge(r[["sample_id", "status", "candidates", "tree_n", "added_after",
                   "first_add", "bytes", "path_exists"]],
                on="sample_id", how="left")

    out_rows, digest = [], []
    for row in m.itertuples():
        sid = row.sample_id
        status = str(row.status)
        if status in ("clone_failed", "anchor_missing", "worker_error") or status.startswith(("clone_failed", "tree_failed")):
            out_rows.append((sid, row.part, "G7", "unverifiable", "仓库/锚点不可达"))
            continue
        try:
            cands = json.loads(row.candidates) if row.candidates else []
        except Exception:                                   # noqa: BLE001
            cands = []
        kinds = {c["match"] for c in cands}

        # ---- exists 桶
        # 规则：原路径存在且文件 >= 800 字节 → E1（子样本另做人工复核，见 FINDINGS）
        # 其余（路径靠兜底命中、或文件过小）一律进 DIGEST 人读
        if row.part == "exists":
            try:
                nbytes = float(row.bytes)
            except (TypeError, ValueError):
                nbytes = -1.0
            if truthy(row.path_exists) and nbytes >= 800:
                out_rows.append((sid, row.part, "E1", "implemented_here",
                                 f"原路径存在且 {int(nbytes)}B（>=800B 规则）"))
            else:
                digest.append((sid, row, cands, f"bytes={nbytes:.0f}，需人读"))
            continue

        # ---- ghost 桶：规则
        if is_delete_task(row.task_text, row.code_path):
            out_rows.append((sid, row.part, "G8", "deletion_task", "任务本身要求删除/重命名该路径"))
            continue
        if truthy(row.is_tech):
            out_rows.append((sid, row.part, "G5", "not_a_path", "引用是库名/纯扩展名"))
            continue
        if truthy(row.is_glob):
            if "glob" in kinds and cands:
                out_rows.append((sid, row.part, "G9", "glob_expands", f"通配展开命中 {len(cands)} 个真实文件"))
            else:
                out_rows.append((sid, row.part, "G5", "not_a_path", "通配未命中任何文件"))
            continue
        if truthy(row.added_after):
            out_rows.append((sid, row.part, "G6", "implemented_later", "该路径在锚点之后才创建"))
            continue
        if "moved" in kinds:
            mv = [c["path"] for c in cands if c["match"] == "moved"][0]
            out_rows.append((sid, row.part, "G2", "implemented_elsewhere", f"同内容文件已移到 {mv}"))
            continue
        if not cands:
            out_rows.append((sid, row.part, "G1", "not_found", "全树无同名、无关键词命中"))
            continue
        digest.append((sid, row, cands, "有候选，需人读"))

    v = pd.DataFrame(out_rows, columns=["sample_id", "part", "final_code", "ai_verdict", "ai_note"])
    v.to_csv(os.path.join(C.ANN, f"verdicts_{a.tier}_rule.csv"), index=False, encoding="utf-8-sig")

    # ---- 摘要
    print(f"[{a.tier}] 共 {len(m)} 条；规则判定 {len(v)} 条，待读 {len(digest)} 条")
    print("\n规则判定分布：")
    print(v.groupby(["part", "final_code"]).size().to_string())
    print("\n待读：")
    print(pd.Series([d[0][:1] + "|" + (d[1].part if hasattr(d[1], 'part') else '')
                     for d in digest]).value_counts().to_string())

    # ---- digest
    os.makedirs(os.path.join(C.TRANS, a.tier), exist_ok=True)
    p = os.path.join(C.TRANS, a.tier, "DIGEST.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# 待人工判读：{a.tier}（{len(digest)} 条）\n\n")
        f.write("规则：看 cited 路径与候选文件，判断「任务要求的实现是否存在」。\n")
        f.write("判定码见 codebook.md v1.2（G1/G2/G4/G5/G6/G7/G8/G9 + E1–E4）。\n\n")
        for sid, row, cands, why in digest:
            f.write(f"## {sid} [{row.part}] `{row.repo_name}`\n")
            f.write(f"- cited: `{row.code_path}`\n")
            f.write(f"- task : {str(row.task_text)[:170]}\n")
            f.write(f"- why  : {why} | cands={[c['path'] for c in cands][:3]}\n")
            for cand in cands[:1]:
                b = head(row.repo_name, row.anchor_sha, cand["path"], 5)
                if b:
                    f.write(f"```{cand['path']} ({cand['match']})\n{b}\n```\n")
            f.write("\n")
    print(f"\n-> {p}")


if __name__ == "__main__":
    main()

