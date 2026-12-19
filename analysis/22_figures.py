# -*- coding: utf-8 -*-
"""22_figures.py —— 报告用图（从结果 JSON 生成）。"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RES, FIG, log

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 200
C_MATCH, C_NEAR, C_DIV, C_MISS = "#2E7D32", "#F9A825", "#C62828", "#9E9E9E"


def load(name):
    with open(os.path.join(RES, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- 图1 台账
led = load("ledger")
mods = ["labels", "lifecycle", "batch", "binding", "accretion", "depth", "pr", "structure", "constructs"]
zh = {"labels": "标签审计", "lifecycle": "生命周期", "batch": "生成批次", "binding": "兑现/幽灵",
      "accretion": "规格增生", "depth": "深度", "pr": "PR 耦合", "structure": "结构诊断",
      "constructs": "隐变量"}
mat = {m: {"match": 0, "near": 0, "diverge": 0, "missing": 0} for m in mods}
for r in led["rows"]:
    mat[r["module"]][r["status"]] += 1
fig, ax = plt.subplots(figsize=(9.2, 4.6))
y = np.arange(len(mods))
left = np.zeros(len(mods))
for key, color, label in [("match", C_MATCH, "完全复现"), ("near", C_NEAR, "接近"),
                          ("diverge", C_DIV, "偏离"), ("missing", C_MISS, "未复现")]:
    vals = np.array([mat[m][key] for m in mods])
    ax.barh(y, vals, left=left, color=color, label=label, height=0.62)
    for i, v in enumerate(vals):
        if v:
            ax.text(left[i] + v / 2, y[i], str(v), va="center", ha="center", fontsize=8,
                    color="white" if key != "near" else "#333333")
    left += vals
ax.set_yticks(y)
ax.set_yticklabels([zh[m] for m in mods], fontsize=10)
ax.invert_yaxis()
ax.set_xlabel("目标数字个数")
ax.legend(ncol=4, fontsize=9, loc="lower right", frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_ledger.png"))
plt.close(fig)

# ---------------------------------------------------------------- 图2 构念相关
c = load("constructs")
corr = c["discriminant"]
names = ["V1 前置度", "V2 甩下距离", "V3 兑现", "V4 增生", "V5 深度"]
M = np.array([[corr[a][b] for b in ["V1", "V2", "V3", "V4", "V5"]] for a in ["V1", "V2", "V3", "V4", "V5"]])
fig, ax = plt.subplots(figsize=(5.4, 4.6))
im = ax.imshow(M, cmap="RdBu_r", vmin=-0.4, vmax=0.4)
ax.set_xticks(range(5), names, fontsize=9, rotation=28, ha="right")
ax.set_yticks(range(5), names, fontsize=9)
for i in range(5):
    for j in range(5):
        ax.text(j, i, f"{M[i, j]:.3f}", ha="center", va="center", fontsize=8.5,
                color="white" if abs(M[i, j]) > 0.25 else "#222222")
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_construct_corr.png"))
plt.close(fig)

# ---------------------------------------------------------------- 图3 V4 单调性
rob = load("robustness")
v4 = rob["checks"]["v4_monotonicity"]["table"]
accs = ["0", "1", "2", "3"]
labels = ["0\n从未增生", "1\n>30 天", "2\n3–30 天", "3\n±3 天原子"]
stale = [v4[a]["stale_med"] for a in accs]
lag = [v4[a]["lag_med"] if v4[a]["lag_med"] is not None else np.nan for a in accs]
fig, ax1 = plt.subplots(figsize=(6.6, 3.9))
x = np.arange(4)
bars = ax1.bar(x - 0.18, stale, width=0.34, color="#3F6FB5", label="甩下距离中位（天）")
bx = ax1.bar(x + 0.18, [0 if np.isnan(v) else v for v in lag], width=0.34, color="#E07B39",
             label="|lag| 中位（天）")
for i, b in enumerate(bars):
    ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{stale[i]:.1f}", ha="center", fontsize=8)
ax1.set_xticks(x, labels, fontsize=9)
ax1.set_ylabel("天")
ax1.legend(fontsize=8.5, frameon=False)
ax1.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_v4_monotonic.png"))
plt.close(fig)

# ---------------------------------------------------------------- 图4 V5 × 字节分层
tab = rob["checks"]["depth_beyond_bytes"]["alive_by_bytes_x_v5q"]
bq = sorted(tab.keys(), key=int)
fig, ax = plt.subplots(figsize=(6.4, 4.0))
colors = plt.cm.Blues(np.linspace(0.35, 0.9, 5))
for q in bq:
    vals = [tab[q][str(k)] for k in range(5)]
    ax.plot(range(1, 6), vals, marker="o", ms=4, color=colors[int(q)], label=f"字节五分位 {int(q)+1}")
ax.set_xticks(range(1, 6), ["V5 Q1", "Q2", "Q3", "Q4", "Q5"], fontsize=9)
ax.set_ylabel("90 天后仍活跃比例")
ax.legend(fontsize=7.8, frameon=False, ncol=2)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_v5_bytes.png"))
plt.close(fig)

# ---------------------------------------------------------------- 图5 聚类 CI + 前瞻 AUC
boot = rob["checks"]["cluster_bootstrap"]
keys = ["V1_vs_frozen30", "V4_vs_staleness", "V5_vs_alive", "V3_vs_frozen30"]
nm = ["V1 × 早期冻结", "V4 × 甩下距离", "V5 × 90 天活跃", "V3 × 早期冻结"]
rho = [boot[k]["rho"] for k in keys]
lo = [boot[k]["ci_low"] for k in keys]
hi = [boot[k]["ci_high"] for k in keys]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
y = np.arange(len(keys))
ax.errorbar(rho, y, xerr=[np.array(rho) - np.array(lo), np.array(hi) - np.array(rho)],
            fmt="o", color="#1F3864", ecolor="#8FAADC", capsize=4, ms=6)
ax.axvline(0, color="#999999", lw=0.8, ls="--")
ax.set_yticks(y, nm, fontsize=9)
ax.invert_yaxis()
ax.set_xlabel("Spearman ρ（仓库聚类 bootstrap 95%CI）")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_cluster_ci.png"))
plt.close(fig)

log("figures done")

