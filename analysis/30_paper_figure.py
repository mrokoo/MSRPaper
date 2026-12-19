# -*- coding: utf-8 -*-
"""30_paper_figure.py — regenerate the paper's Figure 1 (KM curve + hazard).

Output: out/figures/fig_lifecycle.pdf and out/figures/fig_lifecycle.png
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_master, DATA, FIG

OUT = FIG
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 7.5,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "pdf.fonttype": 42,
})

Tsnap = pd.Timestamp("2026-07-01", tz="UTC")
DAY = 86400.0

m = load_master(cols=["file_url_sha16", "file_first_commit_at", "file_total_commits"])
cm = pd.read_parquet(os.path.join(DATA, "spec_file_commits.parquet"),
                     columns=["file_url_sha16", "commit_sha", "authored_at"])
cm["ts"] = pd.to_datetime(cm.authored_at, errors="coerce", utc=True)
cm = cm[cm.ts <= pd.Timestamp("2026-07-31", tz="UTC")]
cm = cm.drop_duplicates(["file_url_sha16", "commit_sha"]).sort_values("ts")
cm["rk"] = cm.groupby("file_url_sha16").cumcount()
first = cm[cm.rk == 0].set_index("file_url_sha16").ts
second = cm[cm.rk == 1].set_index("file_url_sha16").ts
keys = set(m.file_url_sha16)
idx = pd.Index([k for k in first.index if k in keys])
f, s = first.reindex(idx), second.reindex(idx)
age = (Tsnap - f).dt.total_seconds() / DAY
ev = (s.notna() & (s <= Tsnap)).astype(int)
tt = np.where(ev == 1, (s - f).dt.total_seconds() / DAY, age)
ok = (age > 0).values & ~np.isnan(tt)
tt, ev = tt[ok], ev.values[ok]
print("n", len(tt), "events", ev.sum())

# KM：按唯一时间点计算乘积限估计
order = np.argsort(tt)
t_sorted, e_sorted = tt[order], ev[order]
n = len(t_sorted)
uniq, counts = np.unique(t_sorted, return_counts=True)
events = pd.Series(e_sorted).groupby(t_sorted).sum().values
S = 1.0
grid_t, grid_s = [0.0], [1.0]
at_risk = n
for ut, nev, cnt in zip(uniq, events, counts):
    S *= (1 - nev / at_risk)
    at_risk -= cnt
    grid_t.append(ut)
    grid_s.append(S)
grid_t = np.array(grid_t)
grid_s = np.array(grid_s)


def S_at(x):
    j = np.searchsorted(grid_t, x, side="right") - 1
    return grid_s[max(j, 0)]


# 风险率
def hazard(lo, hi):
    pt = np.clip(np.clip(tt, lo, hi) - lo, 0, None).sum()
    e = ((tt > lo) & (tt <= hi) & (ev == 1)).sum()
    return 1000 * e / pt


wins = [(0, 1), (1, 7), (7, 30), (30, 90), (90, 180), (180, 365)]
hz = [hazard(a, b) for a, b in wins]
labels = ["[0,1)", "[1,7)", "[7,30)", "[30,90)", "[90,180)", "[180,365)"]
print("S90", S_at(90), "S365", S_at(365), "hazard", [round(x, 3) for x in hz])

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.05), gridspec_kw={"wspace": 0.32})
ax = axes[0]
ax.step(grid_t, 1 - grid_s, where="post", color="#1F3864", lw=1.1)
ax.set_xlim(-5, 370)
ax.set_ylim(0, 0.30)
ax.set_xlabel("Days since first commit")
ax.set_ylabel("Probability of a later edit")
ann = [(30, "17.5%", (4, -11)), (90, "19.8%", (4, 6)), (365, "22.2%", (-8, 8))]
for x, lab, off in ann:
    y = 1 - S_at(x)
    ax.plot([x], [y], marker="o", ms=2.6, color="#C0392B", zorder=5)
    ax.annotate(lab, (x, y), textcoords="offset points", xytext=off,
                color="#C0392B", ha="left" if off[0] > 0 else "right")
ax.grid(axis="y", ls=":", lw=0.4, color="#999999")
ax.set_axisbelow(True)
ax.text(-0.16, 1.03, "(a)", transform=ax.transAxes, fontsize=8, fontweight="bold")

ax = axes[1]
x = np.arange(len(hz))
ax.bar(x, hz, width=0.62, color="#4A7EBB", edgecolor="#1F3864", linewidth=0.4)
ax.set_yscale("log")
ax.set_ylim(0.05, 200)
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=38, ha="right", fontsize=6.5)
ax.set_ylabel("Edits per 1,000 file-days (log)")
for xi, v in zip(x, hz):
    ax.text(xi, v * 1.15, f"{v:.2f}" if v < 10 else f"{v:.1f}", ha="center", va="bottom", fontsize=6.2)
ax.grid(axis="y", ls=":", lw=0.4, color="#999999")
ax.set_axisbelow(True)
ax.text(-0.16, 1.03, "(b)", transform=ax.transAxes, fontsize=8, fontweight="bold")

fig.tight_layout(pad=0.3)
fig.savefig(os.path.join(OUT, "fig_lifecycle.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT, "fig_lifecycle.png"), dpi=300, bbox_inches="tight")
print("saved")

