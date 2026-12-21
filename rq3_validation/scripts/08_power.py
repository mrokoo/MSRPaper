# -*- coding: utf-8 -*-
"""样本量与功效：我到底查了多少、这些量能支撑什么结论。"""
from __future__ import annotations

import math
import os

import numpy as np
import pandas as pd

import common as C


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def icc_binary(df: pd.DataFrame, value: str, cluster: str) -> dict:
    """一维随机效应 ICC(1)（二元变量，按仓库聚类）。"""
    g = df.groupby(cluster)[value].agg(["mean", "size"])
    k = len(g)
    if k < 2:
        return {"icc": float("nan"), "n_clusters": k}
    n_i = g["size"].to_numpy(float)
    m_i = g["mean"].to_numpy(float)
    grand = df[value].mean()
    k0 = (n_i.sum() - (n_i ** 2).sum() / n_i.sum()) / (k - 1)
    ssb = (n_i * (m_i - grand) ** 2).sum()
    ssw = ((n_i - 1) * m_i * (1 - m_i)).sum() * (n_i.sum() / max(n_i.sum() - k, 1))
    msb = ssb / (k - 1)
    msw = ssw / max(n_i.sum() - k, 1)
    icc = (msb - msw) / (msb + (k0 - 1) * msw) if (msb + (k0 - 1) * msw) > 0 else float("nan")
    return {"icc": float(icc), "n_clusters": k, "avg_cluster_size": float(n_i.mean())}


print("=" * 74)
for tier in ("pilot", "main", "spread"):
    s = pd.read_csv(os.path.join(C.DATA, f"sample_{tier}.csv"), dtype=str).fillna("")
    rp = os.path.join(C.DATA, f"resolve_{tier}.csv")
    if os.path.isfile(rp):
        r = pd.read_csv(rp, dtype=str).fillna("")
        m = s.merge(r[["sample_id", "status"]], on="sample_id", how="left")
        ok = m[m.status.isin(["missing", "path_exists"])]
    else:
        # 尚未解析：按设计值报（未计仓库流失）
        m, ok = s, s
        m = m.assign(status="unresolved")

    print(f"\n[{tier}] 抽样 {len(m)} 条 / {m.repo_name.nunique()} 仓库")
    print(f"  可复算 {len(ok)} 条 / {ok.repo_name.nunique()} 仓库"
          f"（损失 {len(m)-len(ok)} 条，全是仓库消失/锚点不可达）")
    for part in ("ghost", "exists"):
        sub = ok[ok.part == part]
        print(f"  {part:6s}: {len(sub):3d} 条 / {sub.repo_name.nunique():2d} 仓库 "
              f"(平均 {len(sub)/max(sub.repo_name.nunique(),1):.1f} 条/仓库)")

    # 每个仓库贡献几条
    if tier == "main":
        g = ok[ok.part == "ghost"]
        vc = g.repo_name.value_counts()
        print(f"  ghost 桶：单仓贡献中位 {vc.median():.0f}，最大 {vc.max()}；"
              f"贡献 ≥5 条的仓库 {int((vc>=5).sum())} 个（覆盖 {int(vc[vc>=5].sum())} 条）")

print("\n" + "=" * 74)
print("路径检查变量的聚类效应（用 main 的 372 条估计，用于外推 PPV 的设计效应）")
s = pd.read_csv(os.path.join(C.DATA, "sample_main.csv"), dtype=str).fillna("")
r = pd.read_csv(os.path.join(C.DATA, "resolve_main.csv"), dtype=str).fillna("")
m = s.merge(r[["sample_id", "status", "path_exists"]], on="sample_id", how="left")
m = m[m.status.isin(["missing", "path_exists"])].copy()
m["exact_present"] = pd.to_numeric(m.path_exists, errors="coerce").fillna(0)
res = icc_binary(m, "exact_present", "repo_name")
print(f"  ICC(1) = {res['icc']:.3f}   仓库数 {res['n_clusters']}，平均每仓 {res['avg_cluster_size']:.1f} 条")
deff = 1 + (res["avg_cluster_size"] - 1) * max(res["icc"], 0)
print(f"  设计效应 deff ≈ 1 + (m-1)·ICC = {deff:.2f}")

print("\n" + "=" * 74)
print("PPV 的 95% 区间宽度（Wilson，p=0.7；含 deff 修正）")
print(f"{'n(ghost)':>9} {'宽度(无deff)':>14} {'宽度(deff)':>12} {'能支撑的结论':>26}")
for n in (15, 30, 50, 100, 200, 284, 327):
    lo, hi = wilson(int(round(0.7 * n)), n)
    w1 = (hi - lo) * 100
    n_eff = n / deff
    lo2, hi2 = wilson(int(round(0.7 * n_eff)), max(int(round(n_eff)), 2))
    w2 = (hi2 - lo2) * 100
    tag = ("只能看方向" if n < 50 else
           "粗估" if n < 150 else
           "可写进论文" if n < 400 else "稳")
    print(f"{n:>9} {w1:>12.1f}pp {w2:>10.1f}pp {tag:>26}")

print("\n" + "=" * 74)
print("试点 PPV 的区间（实际观测 10/15 与 13/15）")
for k, lab in ((10, "G1 only（完全无实现）"), (13, "G1+G8（路径不存在，不论原因）")):
    lo, hi = wilson(k, 15)
    print(f"  {k}/15 = {k/15*100:.1f}%  95% CI {lo*100:.1f}–{hi*100:.1f}%   [{lab}]")

print("\n" + "=" * 74)
print("全量扫描项（不是抽样，无抽样误差）")
tk = pd.read_parquet(os.path.join(C.DATA, "ghost_task_kind.parquet"))
print(f"  ghost 任务类型扫描：n = {len(tk):,}（全量 34,227）")
print(f"  删除类占比 {(tk.task_kind=='delete_or_rename').mean()*100:.1f}%")
print("  -> 这个数只受正则分类误差影响，不受抽样误差影响")

