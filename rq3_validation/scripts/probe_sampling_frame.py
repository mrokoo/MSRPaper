# -*- coding: utf-8 -*-
"""RQ3 人工验证抽样设计探针：只看抽样框的结构，不改任何数据。"""
import os
import numpy as np
import pandas as pd

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

cr = pd.read_parquet(os.path.join(DATA, "openspec_code_refs.parquet"),
                     columns=["id", "repo_name", "artifact_path", "code_path",
                              "task_done", "anchor_sha", "exists_at_anchor", "resolved_path"])

cr["done"] = cr.task_done == 1
cr["exists"] = cr.exists_at_anchor.where(cr.exists_at_anchor.isin([0, 1]))
cr["ghost"] = cr.done & (cr.exists == 0)

print("=== 0. 总量 ===")
print("refs total          :", len(cr))
print("done=1              :", int(cr.done.sum()))
print("exists in {0,1}     :", int(cr.exists.notna().sum()))
print("done & checkable    :", int((cr.done & cr.exists.notna()).sum()))
print("GHOST (done&ex=0)   :", int(cr.ghost.sum()))
print("EXISTS (done&ex=1)  :", int((cr.done & (cr.exists == 1)).sum()))

g = cr[cr.ghost]
e = cr[cr.done & (cr.exists == 1)]

print("\n=== 1. 锚点与路径可用性 ===")
print("ghost 中 anchor_sha 为空:", int((g.anchor_sha.isna() | (g.anchor_sha == "")).sum()))
print("ghost 中 resolved_path 为空:", int((g.resolved_path.isna() | (g.resolved_path == "")).sum()))
print("ghost 中 code_path 为空:", int((g.code_path.isna() | (g.code_path == "")).sum()))

print("\n=== 2. 仓库聚集 ===")
for name, df in [("ghost", g), ("exists", e)]:
    rp = df.repo_name.value_counts()
    print(f"[{name}] refs={len(df)} repos={len(rp)}  refs/repo 中位={rp.median():.0f} p90={rp.quantile(.9):.0f} max={rp.max()}")
    cum = rp.sort_values(ascending=False).cumsum() / len(df)
    for k in (1, 5, 20, 50, 100):
        if k <= len(cum):
            print(f"        top{k:>3} repos 占 {cum.iloc[k-1]*100:5.1f}% 的 refs")

print("\n=== 3. 抽样可行性：抽 n 条 ghost 会涉及多少仓库 ===")
rng = np.random.default_rng(20261206)
repo_arr = g.repo_name.to_numpy()
for n in (100, 200, 300, 400):
    res = []
    for _ in range(200):
        idx = rng.choice(len(repo_arr), size=n, replace=False)
        res.append(pd.Series(repo_arr[idx]).nunique())
    res = np.array(res)
    print(f"  简单随机抽 {n:>3} 条 → 期望 {res.mean():5.1f} 个仓库 (p95={np.percentile(res,95):.0f})")

print("\n=== 4. 按仓库 ghost 数量分层 ===")
rp = g.repo_name.value_counts()
bins = [0, 1, 2, 4, 9, 29, 99, 10**9]
labels = ["1", "2", "3-4", "5-9", "10-29", "30-99", "100+"]
tab = pd.cut(rp, bins=bins, labels=labels).value_counts().reindex(labels)
print(tab.to_string())
print("\n各层覆盖的 refs 份额:")
for lab in labels:
    repos = rp[pd.cut(rp, bins=bins, labels=labels) == lab].index
    n_ref = int((g.repo_name.isin(repos)).sum())
    print(f"  ghost 数 {lab:>6} 的仓库: {len(repos):>5} 个, 覆盖 ghost refs {n_ref:>6} ({n_ref/len(g)*100:5.1f}%)")

print("\n=== 5. 收窄口径（复刻 is_tech_name）===")
import re
TECH = {"next.js","node.js","chart.js","three.js","alpine.js","commander.js","xterm.js","highlight.js",
        "llama.cpp","vue.js","react","react-dom","express","angular","d3","jquery","axios","typescript",
        "javascript","python","node","npm","yarn","pnpm","bun","deno","docker","kubernetes","nginx",
        "redis","postgres","mongodb","sqlite","webpack","vite","babel","eslint","prettier","jest",
        "vitest","pytest","flask","django","fastapi","spring","laravel","rails","dotnet","gradle","maven"}
RE_EXT = re.compile(r"^\.[a-z0-9]+(\.[a-z0-9]+)*$")
RE_GLOB = re.compile(r"^[^/]*[*?{}\[\]][^/]*$")

def is_tech(p):
    s = str(p).strip().lower()
    return s in TECH or bool(RE_EXT.match(s)) or bool(RE_GLOB.match(s))

cr["depth"] = cr.code_path.str.count("/") + 1
cr["tech"] = cr.code_path.map(is_tech)
narrow = (cr.depth >= 2) & ~cr.tech
print("ghost 中 narrow :", int((cr.ghost & narrow).sum()), "/", len(g),
      f"= {(cr.ghost & narrow).sum()/len(g)*100:.1f}%")
print("ghost 中 tech/pseudo :", int((cr.ghost & cr.tech).sum()),
      f"= {(cr.ghost & cr.tech).sum()/len(g)*100:.1f}%")
print("ghost 中 depth==1 :", int((cr.ghost & (cr.depth == 1)).sum()),
      f"= {(cr.ghost & (cr.depth == 1)).sum()/len(g)*100:.1f}%")

print("\n=== 6. ghost code_path 样例（判断解析噪声形态）===")
for s in g.code_path.sample(25, random_state=7):
    print("   ", s)
