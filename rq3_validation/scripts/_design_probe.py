# -*- coding: utf-8 -*-
"""定样本量前必须确认的两件事：
1) ghost × (archived × 解析率层) 的单元大小 —— 决定分层是否可行
2) ghost 引用的候选匹配类型 —— 决定"有候选"能不能直接判非 ghost
   关键：若发布方真做「同名兜底」，ghost 引用里就不该出现 basename 命中。
"""
from __future__ import annotations

import json
import os
from collections import Counter

import pandas as pd

import common as C

cr = C.load_refs()
rep = C.repo_table(cr)
g = cr[cr.ghost].merge(rep, left_on="repo_name", right_index=True, how="left")
g["band"] = pd.cut(g.resolution_rate, bins=C.BAND_EDGES, labels=C.BAND_LABELS,
                   include_lowest=True)

print("=== 1. ghost 单元大小：(archived × 解析率层) ===")
t = g.pivot_table(index="archived", columns="band", values="id", aggfunc="count",
                  observed=False).fillna(0).astype(int)
print(t.to_string())
print("\n每列合计：", t.sum().to_dict(), " 总计:", int(t.values.sum()))

print("\n=== 2. ghost 引用的候选类型（main 抽样，284 条可复算）===")
r = pd.read_csv(os.path.join(C.DATA, "resolve_main.csv"), dtype=str).fillna("")
s = pd.read_csv(os.path.join(C.DATA, "sample_main.csv"), dtype=str).fillna("")
m = s.merge(r[["sample_id", "status", "candidates"]], on="sample_id", how="left")
m = m[(m.part == "ghost") & m.status.isin(["missing", "path_exists"])]
kinds = Counter()
has_basename = 0
dist = Counter()
for row in m.itertuples():
    try:
        cs = json.loads(row.candidates) if row.candidates else []
    except Exception:                                       # noqa: BLE001
        cs = []
    ks = sorted({c["match"] for c in cs})
    kinds.update(ks)
    dist[len(cs)] += 1
    if "basename" in ks:
        has_basename += 1
print("  候选类型计数：", dict(kinds))
print("  候选数分布（0/1/2-3/4+）：",
      {k: dist[k] for k in sorted(dist) if k <= 3}, " 4+:", sum(v for k, v in dist.items() if k >= 4))
print(f"  **含 basename 命中的 ghost 引用：{has_basename} / {len(m)}**")
if has_basename == 0:
    print("  -> 证实：发布方的兜底确实是「同名」级别，ghost 里没有同名命中")
else:
    print("  -> 说明：发布方的兜底比「同名」更严格（可能是路径后缀匹配），需修正规则描述")
