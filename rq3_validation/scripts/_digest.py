# -*- coding: utf-8 -*-
"""生成紧凑判读摘要：每条引用几行，够判断就够。"""
import json
import os
import subprocess

import pandas as pd

import common as C

TIER = "pilot"


def show(repo, sha, path, n=10):
    d = os.path.join(C.REPOS, C.repo_slug(repo))
    p = subprocess.run(["git", "show", f"{sha}:{path}"], cwd=d, capture_output=True, timeout=120)
    if p.returncode != 0:
        return None
    lines = p.stdout.decode("utf-8", "replace").splitlines()
    return "\n".join(lines[:n])


s = pd.read_csv(os.path.join(C.DATA, f"sample_{TIER}.csv"), dtype=str).fillna("")
r = pd.read_csv(os.path.join(C.DATA, f"resolve_{TIER}.csv"), dtype=str).fillna("").set_index("sample_id")

for _, row in s.iterrows():
    sid = row.sample_id
    if sid not in r.index:
        continue
    rs = r.loc[sid]
    if rs.status in ("clone_failed", "anchor_missing", "worker_error", "tree_failed"):
        print(f"\n### {sid} [{row.part}] {row.repo_name}  -- UNVERIFIABLE ({rs.status})")
        continue
    cands = json.loads(rs.candidates) if rs.candidates else []
    print(f"\n### {sid} [{row.part}] archived={row.archived} {row.repo_name}  tree_n={rs.tree_n}")
    print(f"  path: {row.code_path}   exact_exists={rs.path_exists} bytes={rs.bytes} "
          f"added_after={rs.added_after} n_cands={len(cands)}")
    print(f"  task: {str(row.task_text)[:150]}")
    if cands:
        print(f"  cands: {[c['path'] for c in cands][:5]}")
    target = row.code_path if rs.path_exists == "1" else (cands[0]["path"] if cands else None)
    if target:
        body = show(row.repo_name, row.anchor_sha, target)
        if body:
            print("  ---8<---")
            for ln in body.splitlines():
                print("  | " + ln)
