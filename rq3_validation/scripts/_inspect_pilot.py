# -*- coding: utf-8 -*-
import json

import pandas as pd

r = pd.read_csv(r"rq3_validation\data\resolve_pilot.csv").fillna("")
s = pd.read_csv(r"rq3_validation\data\sample_pilot.csv").fillna("")
m = s.merge(r, on="sample_id", how="left", suffixes=("", "_r"))

print("=== clone_failed / 其他失败 ===")
bad = m[m.status.isin(["clone_failed", "worker_error", "anchor_missing"])]
for row in bad.itertuples():
    print(f"  {row.sample_id} {row.repo_name:38s} {row.status:14s} {str(row.detail)[:110]}")

print("\n=== exists 桶中我们判为 missing 的（与发布标签不一致）===")
dis = m[(m.part == "exists") & (m.status == "missing")]
for row in dis.itertuples():
    c = json.loads(row.candidates) if row.candidates else []
    print(f"  {row.sample_id} {row.repo_name:34s} {row.code_path}")
    print(f"       cands={len(c)} added_after={row.added_after} moved={bool(row.matched_blob)} "
          f"bytes={row.bytes} tree_n={row.tree_n}")
    if c:
        print(f"       -> {[x['path'] for x in c][:4]}")

print("\n=== ghost 桶的候选分布 ===")
g = m[m.part == "ghost"]
for row in g.itertuples():
    c = json.loads(row.candidates) if row.candidates else []
    kinds = sorted({x["match"] for x in c})
    print(f"  {row.sample_id} {row.code_path[:58]:58s} cands={len(c):2d} {kinds} "
          f"added_after={row.added_after} moved={bool(row.matched_blob)}")
