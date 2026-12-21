# -*- coding: utf-8 -*-
"""锚点语义探针：ghost 率是否随 change 状态（归档/未归档）与锚点时刻而变。"""
import os

import pandas as pd

import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))

import common as C

cr = C.load_refs()
cr["archived"] = cr.change_dir.str.contains("/archive/", regex=False)
d = cr[cr.done & cr.exists.notna()].copy()

print("=== 1. 勾选引用按 change 状态 ===")
t = d.groupby("archived").agg(refs=("exists", "size"), ghost=("exists", lambda s: (s == 0).sum()))
t["ghost_rate"] = t.ghost / t.refs
print(t.to_string())

print("\n=== 2. ghost 引用来自哪里 ===")
g = d[d.exists == 0]
print("archived 中的 ghost:", int(g.archived.sum()), f"({g.archived.mean()*100:.1f}% of ghosts)")
print("proposed 中的 ghost:", int((~g.archived).sum()), f"({(~g.archived).mean()*100:.1f}% of ghosts)")

print("\n=== 3. 每个 change 的引用数分布（archived vs proposed）===")
ch = d.groupby(["repo_name", "change_dir"]).agg(
    n=("exists", "size"), ghost=("exists", lambda s: (s == 0).sum()), archived=("archived", "first"))
for a in (True, False):
    sub = ch[ch.archived == a]
    print(f"  archived={a}: changes={len(sub)}  refs={int(sub.n.sum())}  "
          f"ghost_refs={int(sub.ghost.sum())}  ghost_rate={sub.ghost.sum()/sub.n.sum():.4f}")

print("\n=== 4. 旧口径（论文 10.04%）的构成 ===")
print(f"  分母 340,914 = 归档 {int(d[d.archived].shape[0]):,} + 未归档 {int(d[~d.archived].shape[0]):,}")

print("\n=== 5. 抽样表里的 archived 标记 ===")
for tier in ["pilot", "main"]:
    p = os.path.join(C.DATA, f"sample_{tier}.csv")
    if not os.path.isfile(p):
        continue
    s = pd.read_csv(p, dtype=str).fillna("")
    s["archived"] = s.change_dir.str.contains("/archive/", regex=False)
    print(f"  [{tier}]", pd.crosstab(s.part, s.archived).to_dict())
