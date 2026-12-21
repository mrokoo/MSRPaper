# -*- coding: utf-8 -*-
"""探针2：仓库级解析率作为分层变量。"""
import os
import numpy as np
import pandas as pd

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
cr = pd.read_parquet(os.path.join(DATA, "openspec_code_refs.parquet"),
                     columns=["id", "repo_name", "artifact_path", "code_path",
                              "task_done", "anchor_sha", "exists_at_anchor"])

cr["done"] = cr.task_done == 1
cr["exists"] = cr.exists_at_anchor.where(cr.exists_at_anchor.isin([0, 1]))
d = cr[cr.done & cr.exists.notna()].copy()          # 已勾选且可校验
d["depth"] = d.code_path.str.count("/") + 1

# 仓库级解析率 = exists=1 / (exists∈{0,1})  in done refs
rep = d.groupby("repo_name").agg(n=("exists", "size"), k=("exists", "sum"))
rep["rate"] = rep.k / rep.n
g = d[d.exists == 0]

print("=== 1. 仓库级解析率分布（ghost 引用所在仓库）===")
gr = rep.reindex(g.repo_name.unique())
bins = [-0.001, 0.0001, 0.25, 0.5, 0.75, 0.9999, 1.0]
labels = ["0%", "(0,25%]", "(25,50%]", "(50,75%]", "(75,100%)", "100%"]
b = pd.cut(gr.rate, bins=bins, labels=labels)
print(b.value_counts().reindex(labels).to_string())
print()
for lab in labels:
    repos = gr.index[b == lab]
    sub = g[g.repo_name.isin(repos)]
    print(f" 解析率 {lab:>9} : {len(repos):>4} 仓库, {len(sub):>6} ghost refs "
          f"({len(sub)/len(g)*100:5.1f}%), 其中 bare filename {(sub.depth==1).mean()*100:5.1f}%")

print("\n=== 2. 关键风险：整仓从未解析成功 ===")
zero = gr[gr.rate == 0]
print("解析率=0 的仓库:", len(zero), " ghost refs:", int(g.repo_name.isin(zero.index).sum()),
      f"({g.repo_name.isin(zero.index).mean()*100:.1f}%)")
print("这些仓库的 ghost 全是 bare filename 的比例:",
      f"{(g[g.repo_name.isin(zero.index)].depth==1).mean()*100:.1f}%")

print("\n=== 3. 25 个 100+ ghost 仓库的解析率 ===")
big = g.repo_name.value_counts().head(25)
for repo, n in big.items():
    r = rep.loc[repo]
    sub = g[g.repo_name == repo]
    print(f"  {repo[:52]:<52} ghost={n:>4} 仓内解析率={r.rate*100:5.1f}%  bare={((sub.depth==1).mean()*100):4.1f}%")

print("\n=== 4. bare filename vs 有目录的 ghost 分布 ===")
print(g.depth.value_counts().head(6).to_string())
print("\n=== 5. 同一 code_path 在同一仓库重复出现的程度 ===")
dup = g.groupby(["repo_name", "code_path"]).size()
print("distinct (repo,path) 对:", len(dup), " 总 ghost:", len(g),
      f" 重复率={1-len(dup)/len(g):.1%}")
