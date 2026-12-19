# -*- coding: utf-8 -*-
"""specmine 复现项目：公共常量、数据加载与统计工具。

所有脚本共用同一套口径：
    Tsnap = 2026-07-01  分析快照日（数据集抓取日约 2026-07-11，报告口径用 07-01）
    Tcut  = 2026-07-31  提交时间上限（剔除 2032 年脏时间戳）
    universe = spec_files 中 file_total_commits > 0 的 469,322 个文件
    dated    = universe 中 age > 0 的 440,347 个文件
"""
from __future__ import annotations

import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
if not os.path.isdir(DATA):
    _alt = os.path.join(os.path.dirname(ROOT), "data")
    if os.path.isdir(_alt):
        DATA = _alt
OUT = os.path.join(ROOT, "out")
RES = os.path.join(OUT, "results")
FIG = os.path.join(OUT, "figures")
for _d in (OUT, RES, FIG):
    os.makedirs(_d, exist_ok=True)

Tsnap = pd.Timestamp("2026-07-01", tz="UTC")
Tcut = pd.Timestamp("2026-07-31", tz="UTC")
DAY = 86400.0


def log(*a):
    print(*a, flush=True)


def read(name, cols=None):
    import pyarrow.parquet as pq
    return pq.read_table(os.path.join(DATA, name + ".parquet"), columns=cols).to_pandas()


def load_master(cols=None):
    return pd.read_parquet(os.path.join(OUT, "master_files.parquet"), columns=cols)


def load_repos(cols=None):
    return pd.read_parquet(os.path.join(OUT, "master_repos.parquet"), columns=cols)


def load_change(cols=None):
    return pd.read_parquet(os.path.join(OUT, "change_level.parquet"), columns=cols)


def load_constructs(cols=None):
    return pd.read_parquet(os.path.join(OUT, "file_constructs.parquet"), columns=cols)


def save_json(obj, name):
    path = os.path.join(RES, name + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=_json_default)
    log("  ->", path)
    return path


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp,)):
        return o.isoformat()
    return str(o)


# ---------------------------------------------------------------- 统计工具


def pc1_score(df, cols, zscore=True):
    """对 cols 做 PC1 合成。

    返回 (score, weights, alpha, n_used)。
    定向规则：使绝对值最大的载荷为正（与报告一致：所有指标先定向为“越大越强”）。
    """
    x = df[cols].astype(float)
    ok = x.notna().all(axis=1)
    z = x[ok]
    if zscore:
        z = (z - z.mean()) / z.std(ddof=1)
    c = np.corrcoef(z.values, rowvar=False)
    c = np.atleast_2d(c)
    vals, vecs = np.linalg.eigh(c)
    w = vecs[:, -1]
    j = int(np.argmax(np.abs(w)))
    if w[j] < 0:
        w = -w
    score = pd.Series(np.nan, index=df.index)
    score.loc[ok] = z.values @ w
    score = (score - score.mean()) / score.std(ddof=1)
    alpha = cronbach_alpha(z)
    return score, w, alpha, int(ok.sum())


def cronbach_alpha(z):
    k = z.shape[1]
    if k < 2:
        return np.nan
    tot = z.sum(axis=1)
    return k / (k - 1) * (1 - z.var(ddof=1).sum() / tot.var(ddof=1))


def eta2(y, g):
    """单因素 η²；y 为数值，g 为分组标签（NaN 组剔除）。"""
    d = pd.DataFrame({"y": np.asarray(y, float), "g": np.asarray(g)}).dropna()
    if d.empty or d.g.nunique() < 2:
        return np.nan
    grand = d.y.mean()
    ssb = d.groupby("g").y.apply(lambda s: len(s) * (s.mean() - grand) ** 2).sum()
    sst = ((d.y - grand) ** 2).sum()
    return float(ssb / sst) if sst > 0 else np.nan


def spearman(a, b):
    d = pd.DataFrame({"a": a, "b": b}).dropna()
    if len(d) < 10:
        return np.nan
    return float(d.a.corr(d.b, method="spearman"))


def km_curve(time, event, horizons):
    """Kaplan-Meier 估计；返回 {horizon: S(t)} 与事件表。"""
    d = pd.DataFrame({"t": np.asarray(time, float), "e": np.asarray(event, float)}).dropna()
    d = d[d.t >= 0].sort_values("t")
    n = len(d)
    surv = 1.0
    out = {}
    grid = sorted(horizons)
    uniq = d.t.values
    at_risk = n
    i = 0
    times = d.t.values
    events = d.e.values
    idx = 0
    for h in grid:
        while idx < len(d) and times[idx] <= h:
            t = times[idx]
            # process all at this time
            j = idx
            d_i = 0
            while j < len(d) and times[j] == t:
                d_i += events[j]
                j += 1
            if at_risk > 0:
                surv *= 1 - d_i / at_risk
            at_risk -= (j - idx)
            idx = j
        out[float(h)] = float(surv)
    return out


def hazard_table(time, event, bins):
    """人-时风险率：每 1,000 文件日。bins 为 [(lo, hi), ...]。"""
    d = pd.DataFrame({"t": np.asarray(time, float), "e": np.asarray(event, float)}).dropna()
    out = []
    for lo, hi in bins:
        person_time = np.clip(d.t, lo, hi).sub(lo).clip(lower=0).sum()
        ev = ((d.t > lo) & (d.t <= hi) & (d.e == 1)).sum()
        out.append({"window": f"[{lo},{hi})", "events": int(ev),
                    "person_days": float(person_time),
                    "rate_per_1k": float(1000 * ev / person_time) if person_time > 0 else np.nan})
    return out


def weighted_mean_var(y, w):
    w = np.asarray(w, float)
    y = np.asarray(y, float)
    m = np.sum(w * y) / np.sum(w)
    v = np.sum(w * (y - m) ** 2) / np.sum(w)
    return m, v


def icc1(values, groups):
    """单因素随机效应 ICC(1)，不平衡组用平均组大小近似。"""
    d = pd.DataFrame({"y": np.asarray(values, float), "g": np.asarray(groups)}).dropna()
    k = d.g.nunique()
    n = len(d)
    if k < 2 or n <= k:
        return np.nan
    grand = d.y.mean()
    gs = d.groupby("g").y
    ssb = (gs.count() * (gs.mean() - grand) ** 2).sum()
    ssw = ((d.y - d.g.map(gs.mean())) ** 2).sum()
    msb = ssb / (k - 1)
    msw = ssw / (n - k)
    k0 = (n - (gs.count() ** 2).sum() / n) / (k - 1)
    icc = (msb - msw) / (msb + (k0 - 1) * msw)
    return float(icc)


def ols_r2(y, X):
    """最小二乘 R²（含截距）。X 可为 DataFrame 或 ndarray。"""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    X = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    ss_res = (resid ** 2).sum()
    ss_tot = ((y - y.mean()) ** 2).sum()
    return float(1 - ss_res / ss_tot)


def safe_div(a, b):
    return float(a) / float(b) if b else np.nan


def pct(x, nd=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(100 * x, nd)
