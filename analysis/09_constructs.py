# -*- coding: utf-8 -*-
"""09_constructs.py —— 构造两套隐变量并做四道门检验。

A. 新版 5 构念（隐变量选型.docx 定稿）
    V1 前置度 Front-loading : 1-ELR, N7/n, N30/n
    V2 甩下距离 Staleness   : ln(1+max(0,repo_pushed_at-tn))
    V3 兑现 Binding         : 兑现率 r, -幽灵率 g
    V4 增生质量 Accretion   : 有序 0..3（不合成）
    V5 深度 Depth           : 5 个 log1p 结构特征
B. 旧版构念的必要复算（V1 活性），用于对照。

输出 out/file_constructs.parquet、out/results/constructs.json
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (OUT, RES, Tsnap, DAY, log, save_json, load_master,
                    pc1_score, cronbach_alpha, eta2, spearman)

m = load_master()
n_all = len(m)
R = {"n_files": int(n_all)}

# ---------------------------------------------------------------- V1 前置度
v1_cols = ["a1", "a2", "a3"]
v1_ok = m[v1_cols].notna().all(axis=1) & (m.age > 0)
log("V1 sample:", int(v1_ok.sum()))
v1 = m[v1_ok].copy()
score, w, alpha, n_used = pc1_score(v1, v1_cols)
m["V1"] = np.nan
m.loc[v1_ok, "V1"] = score.values
R["V1"] = {
    "n": int(v1_ok.sum()),
    "coverage_history": int((m.file_total_commits > 0).sum()),
    "alpha": float(alpha),
    "loadings": {c: float(x) for c, x in zip(v1_cols, w)},
    "elr0_share": float((v1.elr == 0).mean()),
    "elr_median_multi": float(v1.loc[v1.n >= 2, "elr"].median()),
    "elr_share_front_bin": float((v1.elr == 0).mean()),
    "N7_over_n_median": float(v1.a2.median()),
    "N30_over_n_median": float(v1.a3.median()),
}

# ---------------------------------------------------------------- V2 甩下距离
m["V2"] = np.nan
v2_ok = m.staleness.notna() & (m.file_total_commits > 0)
m.loc[v2_ok, "V2"] = ((m.loc[v2_ok, "staleness"] - m.loc[v2_ok, "staleness"].mean())
                      / m.loc[v2_ok, "staleness"].std(ddof=1))
R["V2"] = {
    "n": int(v2_ok.sum()),
    "median_days": float(m.loc[v2_ok, "staleness_days"].median()),
    "p75": float(m.loc[v2_ok, "staleness_days"].quantile(.75)),
    "p90": float(m.loc[v2_ok, "staleness_days"].quantile(.90)),
    "share_gt30": float((m.loc[v2_ok, "staleness_days"] > 30).mean()),
    "share_gt90": float((m.loc[v2_ok, "staleness_days"] > 90).mean()),
}
mat = m[(m.age >= 365) & v2_ok]
R["V2"]["mature_n"] = int(len(mat))
R["V2"]["mature_median"] = float(mat.staleness_days.median())
R["V2"]["mature_share_gt90"] = float((mat.staleness_days > 90).mean())

# ---------------------------------------------------------------- V3 兑现
m["V3"] = np.nan
v3_ok = m[["b1", "b2"]].notna().all(axis=1)
log("V3 sample:", int(v3_ok.sum()))
v3 = m[v3_ok].copy()
score, w, alpha, _ = pc1_score(v3, ["b1", "b2"])
m.loc[v3_ok, "V3"] = score.values
R["V3"] = {
    "n": int(v3_ok.sum()),
    "alpha": float(alpha),
    "loadings": {"b1": float(w[0]), "b2": float(w[1])},
    "realization_median": float(v3.realization.median()),
    "realization_mean": float(v3.realization.mean()),
    "share_full": float((v3.realization >= 0.999).mean()),
    "ghost_share_all": float((v3.ghost_rate > 0).mean()),
}
_ch = m.drop_duplicates("change_dir").dropna(subset=["realization"])
R["V3"]["change_n"] = int(len(_ch))
R["V3"]["change_mean_realization"] = float(_ch.realization.mean())
R["V3"]["change_share_full"] = float((_ch.realization >= .999).mean())
R["V3"]["archived_only"] = {
    "n": int((v3.path_kind == "openspec_archived_delta").sum()),
    "mean": float(v3.loc[v3.path_kind == "openspec_archived_delta", "realization"].mean()),
    "share_full": float((v3.loc[v3.path_kind == "openspec_archived_delta", "realization"] >= .999).mean()),
}

# ---------------------------------------------------------------- V4 增生
R["V4"] = {
    "n": int(m.acc.notna().sum()),
    "dist": {int(k): int(v) for k, v in m.acc.value_counts().sort_index().items()},
}
R["V4"]["share_atomic"] = float((m.acc == 3).mean() / m.acc.notna().mean())
R["V4"]["lag_median_by_acc"] = {int(k): float(v) for k, v in m.groupby("acc").lag_days.median().items()}
m["V4"] = m["acc"]

# ---------------------------------------------------------------- V5 深度
v5_cols = ["v5_1", "v5_2", "v5_3", "v5_4", "v5_5"]
v5_ok = m[v5_cols].notna().all(axis=1)
log("V5 sample:", int(v5_ok.sum()))
v5 = m[v5_ok].copy()
score, w, alpha, _ = pc1_score(v5, v5_cols)
m["V5"] = np.nan
m.loc[v5_ok, "V5"] = score.values
R["V5"] = {
    "n": int(v5_ok.sum()),
    "alpha": float(alpha),
    "loadings": {c: float(x) for c, x in zip(v5_cols, w)},
    "words_median": float(m.n_words.median()),
    "words_p10": float(m.n_words.quantile(.10)),
    "words_p90": float(m.n_words.quantile(.90)),
    "rho_bytes": float(m.V5.corr(m.n_bytes, method="spearman")),
}

# ---------------------------------------------------------------- 判别效度
sc = m[["V1", "V2", "V3", "V4", "V5"]]
corr = sc.corr(method="spearman")
R["discriminant"] = corr.round(4).to_dict()
off = corr.where(~np.eye(5, dtype=bool))
R["discriminant_max_abs"] = float(np.nanmax(np.abs(off.values)))

# ---------------------------------------------------------------- 标签冗余
m["_tool"] = m.spec_tool
eta = {}
for c in ["V1", "V2", "V3", "V4", "V5"]:
    eta[c] = {"spec_tool": eta2(m[c], m.spec_tool), "spec_role": eta2(m[c], m.spec_role)}
R["eta2"] = eta
R["eta2_max_abs"] = float(np.nanmax([abs(v) for d in eta.values() for v in d.values()]))

# ---------------------------------------------------------------- 信息量
info = {}
for c in ["V1", "V2", "V3", "V4", "V5"]:
    info[c] = {"rho_frozen30": spearman(m[c], m.frozen30), "rho_staleness": spearman(m[c], m.staleness)}
R["info"] = info

# ---------------------------------------------------------------- 分箱冻结率（V1）
m["elr_bin"] = pd.cut(m.elr, [-.001, 0, .05, .2, .5, 1.0001],
                      labels=["0", "(0,5%]", "(5,20%]", "(20,50%]", "(50%,100%]"])
R["frozen_by_elr"] = {
    str(k): {"n": int(v["frozen30"].notna().sum()),
             "frozen30_rate": float(v["frozen30"].mean()), "elr_n": int(v["elr"].notna().sum())}
    for k, v in m.groupby("elr_bin", observed=True)
}
R["frozen30_overall"] = float(m.frozen30.mean())
R["frozen30_n"] = int(m.frozen30.notna().sum())
R["frozen90_overall"] = float(m.frozen90.mean())
R["frozen90_n"] = int(m.frozen90.notna().sum())

# 深度四分位冻结率
m["v5_q"] = pd.qcut(m.V5, 4, labels=["Q1", "Q2", "Q3", "Q4"])
R["frozen_by_v5q"] = {str(k): float(v.frozen30.mean()) for k, v in m.groupby("v5_q", observed=True)}
R["frozen_by_v5q_n"] = int(m.frozen30.notna().sum())

# V4 各档的甩下距离中位数
R["staleness_by_acc"] = {int(k): float(v.staleness_days.median())
                         for k, v in m[m.acc.notna()].groupby("acc")}

# 旧版 V1 活性（用于对照）
m["vstate"] = pd.cut(m.file_total_commits, [-1, 1, 4, 10 ** 9], labels=[0, 1, 2]).astype(float)
R["v1_old"] = {
    "write_once": float((m.file_total_commits == 1).mean()),
    "light": float(m.file_total_commits.between(2, 4).mean()),
    "heavy": float((m.file_total_commits >= 5).mean()),
    "alive90_share": float(m.alive90.mean()),
}

# ---------------------------------------------------------------- 保存
keep = ["file_url_sha16", "repo_name", "V1", "V2", "V3", "V4", "V5", "acc", "elr",
        "frozen30", "frozen90", "a1", "a2", "a3", "b1", "b2", "staleness_days",
        "spec_tool", "spec_role", "path_kind", "age"]
m[keep].to_parquet(os.path.join(OUT, "file_constructs.parquet"), index=False)
save_json(R, "constructs")
log("完成")
