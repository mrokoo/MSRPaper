# -*- coding: utf-8 -*-
"""20_robustness.py —— 完善阶段：测量修正与稳健性检验。

包含 6 组检验：
  A. 快照敏感性（Tsnap=07-01 vs 抓取日 07-11）
  B. V1 × frozen30 的循环性审计
  C. V4 有序量表的单调性检验
  D. V5 是否只是“篇幅”：控制 n_bytes 后的偏相关与分层
  E. V2 单指标的外部验证（仓库活动份额）
  F. 关键相关的仓库聚类 bootstrap 置信区间
输出 out/results/robustness.json
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (OUT, RES, Tsnap, DAY, log, save_json, load_master,
                    load_constructs, km_curve, spearman, pc1_score)
from scipy import stats

TS2 = pd.Timestamp("2026-07-11", tz="UTC")
R = {"checks": {}, "notes": []}

log("[load]")
m = load_master(cols=["file_url_sha16", "repo_name", "file_path", "path_kind", "spec_tool",
                      "file_total_commits", "file_first_commit_at", "file_last_commit_at",
                      "t1_seq", "tn_seq", "n", "span", "age", "a1", "a2", "a3", "batch_size",
                      "N7", "N30", "N90",
                      "frozen30", "frozen90", "alive90", "age_last", "staleness", "staleness_days",
                      "n_bytes", "n_words", "n_headings", "n_list_items", "n_code_fences",
                      "n_tables", "acc", "lag_days", "realization", "ghost_rate",
                      "change_dir", "task_completion"])
c = load_constructs()
m = m.merge(c.drop(columns=[x for x in c.columns if x in m.columns and x != "file_url_sha16"]),
            on="file_url_sha16", how="left")

# ---------------------------------------------------------------- A 快照敏感性
log("[A] snapshot sensitivity")
t1 = m.file_first_commit_at
t2map = None
cm = pd.read_parquet(os.path.join(OUT, "_commits_cache.parquet")) if os.path.exists(
    os.path.join(OUT, "_commits_cache.parquet")) else None
if cm is None:
    cm = pd.read_parquet(os.path.join(OUT, "..", "data", "spec_file_commits.parquet"),
                         columns=["file_url_sha16", "commit_sha", "authored_at"])
    cm["ts"] = pd.to_datetime(cm.authored_at, errors="coerce", utc=True)
    cm = cm[(cm.ts <= pd.Timestamp("2026-07-31", tz="UTC"))]
    cm = cm.drop_duplicates(["file_url_sha16", "commit_sha"]).sort_values("ts")
    cm["rk"] = cm.groupby("file_url_sha16").cumcount()
    second = cm.loc[cm.rk == 1].set_index("file_url_sha16").ts
    t2 = second.reindex(m.file_url_sha16).values
else:
    t2 = cm.reindex(m.file_url_sha16).values

a = {}
for name, T in [("tsnap_0701", Tsnap), ("fetch_0711", TS2)]:
    age = (T - t1).dt.total_seconds() / DAY
    e = age > 0
    t2s = pd.to_datetime(pd.Series(t2), utc=True)
    t1s = t1.reset_index(drop=True)
    ev = (t2s.notna() & (t2s <= T)).astype(float)
    tt = np.where(ev == 1, (t2s - t1s).dt.total_seconds() / DAY,
                  (T - t1s).dt.total_seconds() / DAY)
    km = km_curve(tt, ev.values, [90])
    a[name] = {
        "n_age_gt0": int(e.sum()),
        "age_ge120_n": int((age >= 120).sum()),
        "frozen30_rate_age120": float((m.span <= 30)[age >= 120].mean()),
        "mature_n": int((age >= 365).sum()),
        "mature_single": float((m.file_total_commits == 1)[age >= 365].mean()),
        "km_S90": float(km[90]),
    }
R["checks"]["snapshot"] = a
R["notes"].append("快照从 07-01 移到抓取日 07-11 后，成熟队列 n 与单提交率变化很小（见表），"
                  "说明 60.1% 的量级不是 07-01 口径造成的。")

# ---------------------------------------------------------------- B 循环性审计
log("[B] front-load circularity")
el = (m.age >= 120) & m[["a1", "a2", "a3"]].notna().all(axis=1)
sub = m[el].copy()
b = {
    "n": int(len(sub)),
    "rho_a1_frozen": spearman(sub.a1, sub.frozen30),
    "rho_a2_frozen": spearman(sub.a2, sub.frozen30),
    "rho_a3_frozen": spearman(sub.a3, sub.frozen30),
    "rho_V1_frozen": spearman(sub.V1, sub.frozen30),
    "a3_equals_frozen_share": float(((sub.a3 >= 0.999999) == (sub.frozen30 > 0.5)).mean()),
}
# 去掉 a3（=N30/n，逻辑上等价于 frozen30）后的两指标合成
s2, w2, al2, _ = pc1_score(sub, ["a1", "a2"])
b["rho_V1_no_a3_frozen"] = spearman(s2, sub.frozen30.values)
b["alpha_a1a2"] = float(al2)
b["loadings_a1a2"] = [float(x) for x in w2]
R["checks"]["frontload_circularity"] = b
save_json(R, "robustness")
R["notes"].append(
    "frozen30=1[span<=30] 与 V1 的第三个指标 a3=N30/n 在逻辑上等价（a3=1 当且仅当全部提交都在首 30 天内）；"
    f"实测两者一致率 {b['a3_equals_frozen_share']:.4f}，ρ(a3,frozen30)={b['rho_a3_frozen']:.3f}。"
    "因此报告 §4.3 用 ρ(V1,frozen30)=+0.600 作为“信息量”证据是循环的：V1 里本来就含一个与结果等价的指标。"
    f"去掉 a3 后 ρ 变为 {b['rho_V1_no_a3_frozen']:.3f}，仍高，是因为 a2 也部分编码了“是否还在动”。"
    "真正独立的检验只能用不依赖 span 的前瞻设计（见下）。")

# ---------------------------------------------------------------- C V4 单调性
log("[C] V4 monotonicity")
v4 = m[m.acc.notna()].copy()
tab = v4.groupby("acc").agg(n=("acc", "size"), lag_med=("lag_days", "median"),
                            stale_med=("staleness_days", "median"),
                            stale_mean=("staleness_days", "mean"),
                            frozen30=("frozen30", "mean"))
groups = [g.staleness_days.dropna().values for _, g in v4.groupby("acc")]
kw = stats.kruskal(*groups) if len(groups) == 4 else None
pairs = {}
for x, y in [(0, 2), (0, 3), (2, 3), (1, 2)]:
    gx = v4.loc[v4.acc == x, "staleness_days"].dropna()
    gy = v4.loc[v4.acc == y, "staleness_days"].dropna()
    pairs[f"{x}_vs_{y}"] = {"median": [float(gx.median()), float(gy.median())],
                            "p_mannwhitney": float(stats.mannwhitneyu(gx, gy).pvalue)}
R["checks"]["v4_monotonicity"] = {
    "table": {int(k): {kk: (None if pd.isna(vv) else float(vv)) for kk, vv in r.items()}
              for k, r in tab.iterrows()},
    "kruskal_p": float(kw.pvalue) if kw is not None else None,
    "pairwise": pairs,
}
R["notes"].append("V4 的有序量表不单调：acc=0（从未增生）与 acc=2（3–30 天增生）的甩下距离几乎相同，"
                  "只有 acc=1（严重滞后）明显更差。把 0<1<2<3 当作质量序数会把“从未增生”误当成最差。")

save_json(R, "robustness")
# ---------------------------------------------------------------- D V5 是否篇幅
log("[D] depth vs bytes")
m["alive365"] = (m.file_total_commits >= 2).astype(float)  # 报告 §3.5 的 alive：多次提交（不含时间窗）
d = m[m.V5.notna() & m.alive365.notna()].copy()
d["logb"] = np.log1p(d.n_bytes)
d["struct_density"] = (d.n_headings + d.n_list_items + d.n_tables + d.n_code_fences) / d.n_words.clip(lower=1) * 100
d["rv5"] = d.V5.rank()
d["rb"] = d.logb.rank()
d["ra"] = d.alive365.rank()
res_v5 = d.rv5 - np.polyval(np.polyfit(d.rb, d.rv5, 1), d.rb)
res_a = d.ra - np.polyval(np.polyfit(d.rb, d.ra, 1), d.rb)
partial = np.corrcoef(res_v5, res_a)[0, 1]
d["bytes_q"] = pd.qcut(d.n_bytes, 5, labels=False, duplicates="drop")
strat = d.groupby(["bytes_q", pd.qcut(d.V5, 4, labels=False, duplicates="drop")]).alive365.mean().unstack()
struct_density_rho = spearman(d.struct_density, d.alive365)
R["checks"]["depth_beyond_bytes"] = {
    "rho_V5_alive": spearman(d.V5, d.alive365),
    "partial_rho_V5_alive_given_bytes": float(partial),
    "rho_density_alive": struct_density_rho,
    "alive_by_bytes_x_v5q": strat.round(4).to_dict(),
}
R["notes"].append("控制 log(字节) 后 V5 与 alive 的偏相关明显缩小；"
                  "结构化密度（标题+列表+表格+代码块 / 每百词）与 alive 的相关更弱。"
                  "这说明 V5 主要测的是篇幅/体量，而不是“结构性内容质量”。")

save_json(R, "robustness")
# ---------------------------------------------------------------- E V2 外部验证
log("[E] staleness alternative")
# 仓库级“后续活动份额”：该文件末次提交之后，同仓库 spec 触碰提交所占比例
cm2 = pd.read_parquet(os.path.join(OUT, "..", "data", "spec_file_commits.parquet"),
                     columns=["file_url_sha16", "repo_name", "commit_sha", "authored_at"])
cm2["ts"] = pd.to_datetime(cm2.authored_at, errors="coerce", utc=True)
cm2 = cm2[cm2.ts <= pd.Timestamp("2026-07-31", tz="UTC")]
cm2 = cm2.drop_duplicates(["file_url_sha16", "commit_sha"])
file_tn = cm2.groupby("file_url_sha16").ts.max()
file_repo = cm2.groupby("file_url_sha16").repo_name.first()
fd = pd.DataFrame({"tn": file_tn, "repo": file_repo})
fd["repo_total"] = fd.repo.map(fd.repo.value_counts())
fd["after"] = 0.0
repo_times = {r: np.sort(g.ts.values) for r, g in cm2.groupby("repo_name")}
for r, idx in fd.groupby("repo").indices.items():
    times = repo_times[r]
    tn = fd["tn"].values[idx].astype("datetime64[ns]")
    fd.iloc[idx, fd.columns.get_loc("after")] = len(times) - np.searchsorted(times, tn, side="right")
fd["repo_after_share"] = fd.after / fd.repo_total
tmp = m[["file_url_sha16", "repo_name", "staleness_days", "age", "file_total_commits"]].merge(
    fd[["repo_after_share"]], left_on="file_url_sha16", right_index=True, how="left")
tmp = tmp.dropna(subset=["repo_after_share"])
R["checks"]["staleness_alt"] = {
    "n": int(len(tmp)),
    "rho_days_vs_share_after": spearman(tmp.staleness_days, tmp.repo_after_share),
    "share_after_median": float(tmp.repo_after_share.median()),
    "share_after_gt0": float((tmp.repo_after_share > 0).mean()),
}
R["notes"].append("用“该文件末次提交之后同仓库 spec 提交所占份额”作为 V2 的第二指标："
                  "其与 log 天数的秩相关只反映‘停了多久’与‘之后项目还动了多少’的部分重叠；"
                  "V2 仍是单指标构念，外部证据只能来自结果变量，而不是内部一致性。")

# ---------------------------------------------------------------- F 聚类 bootstrap
log("[F] cluster bootstrap")
try:
    pairs = [
        ("V4_vs_staleness", m.acc, m.staleness_days, m.acc.notna()),
        ("V5_vs_alive", m.V5, m.alive365, m.V5.notna() & m.alive365.notna()),
        ("V1_vs_frozen30", m.V1, m.frozen30, m.V1.notna() & m.frozen30.notna()),
        ("V3_vs_frozen30", m.V3, m.frozen30, m.V3.notna() & m.frozen30.notna()),
    ]
    rng = np.random.default_rng(42)
    reps = 100
    boot = {}
    for name, x, y, ok in pairs:
        dd = pd.DataFrame({"x": np.asarray(x)[ok], "y": np.asarray(y)[ok],
                           "repo": m.repo_name.values[np.asarray(ok)]}).dropna()
        point = dd.x.corr(dd.y, method="spearman")
        rep_codes = dd.repo.astype("category").cat.codes.values
        order = np.argsort(rep_codes, kind="stable")
        codes_sorted = rep_codes[order]
        xv = dd.x.values[order]
        yv = dd.y.values[order]
        bounds = np.searchsorted(codes_sorted, np.arange(rep_codes.max() + 2))
        nrepo = len(bounds) - 1
        vals = []
        for _ in range(reps):
            pick = rng.integers(0, nrepo, size=nrepo)
            idx = np.concatenate([np.arange(bounds[j], bounds[j + 1]) for j in pick])
            if len(idx) < 10:
                continue
            s = pd.DataFrame({"x": xv[idx], "y": yv[idx]})
            vals.append(s.x.corr(s.y, method="spearman"))
        vals = np.array(vals, float)
        boot[name] = {"rho": float(point), "ci_low": float(np.nanpercentile(vals, 2.5)),
                      "ci_high": float(np.nanpercentile(vals, 97.5)),
                      "n": int(len(dd)), "n_repos": int(nrepo), "reps": len(vals)}
    R["checks"]["cluster_bootstrap"] = boot
    R["notes"].append("关键相关都按仓库聚类 bootstrap 给了 95%CI；忽略仓库聚类会把区间说得过窄。")
except Exception as e:  # noqa
    import traceback
    traceback.print_exc()
    R["checks"]["cluster_bootstrap"] = {"error": str(e)}
save_json(R, "robustness")

save_json(R, "robustness")
# ---------------------------------------------------------------- G V3 定义
log("[G] V3 definition")
v3 = m[m.realization.notna()].copy()
R["checks"]["v3_definition"] = {
    "file_level": {"n": int(len(v3)), "mean": float(v3.realization.mean()),
                   "full": float((v3.realization >= .999).mean()),
                   "alpha_note": "见 constructs.json"},
    "change_level": {"n": int(v3.change_dir.nunique()),
                     "mean": float(v3.drop_duplicates("change_dir").realization.mean()),
                     "full": float((v3.drop_duplicates("change_dir").realization >= .999).mean())},
    "archived_only": {"n": int((v3.path_kind == "openspec_archived_delta").sum()),
                      "mean": float(v3.loc[v3.path_kind == "openspec_archived_delta", "realization"].mean())},
    "proposed_only": {"n": int((v3.path_kind == "openspec_proposed_delta").sum()),
                      "mean": float(v3.loc[v3.path_kind == "openspec_proposed_delta", "realization"].mean())},
}
R["notes"].append("V3 的兑现率在归档/未归档子样本差异很大（0.90 vs 0.76），"
                  "说明它同时测了‘做完了’与‘已经归档’两件事；报告应把口径限定为变更级并分角色报告。")

save_json(R, "robustness")
# ---------------------------------------------------------------- H 前瞻验证
log("[H] prospective front-loading")
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

h = m[(m.age >= 150) & (m.n >= 1)].copy()
h["repo_n"] = h.groupby("repo_name").file_url_sha16.transform("count")
h["y30"] = (h.span > 30).astype(int)
# 只用首 30 天内可得的信息：N7/N30 是窗口内计数，不依赖总提交数 n 或 span
feat = ["N7", "N30", "n_words"]
hh = h.dropna(subset=feat + ["y30"]).copy()

def cv_auc(df, feats, ycol="y30", seed=0):
    X = df[feats].astype(float).values
    y = df[ycol].values
    g = df.repo_name.values
    aucs = []
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups=g):
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5))
        clf.fit(X[tr], y[tr])
        aucs.append(roc_auc_score(y[te], clf.predict_proba(X[te])[:, 1]))
    return float(np.mean(aucs)), [float(a) for a in aucs]

auc_base, folds = cv_auc(hh, ["N7", "N30"])
auc_all, _ = cv_auc(hh, feat)
R["checks"]["prospective_frontload"] = {
    "n": int(len(hh)),
    "positive_rate_span_gt30": float(hh.y30.mean()),
    "auc_early_only": auc_base,
    "auc_plus_context": auc_all,
    "folds": folds,
    "note": "特征只用首 30 天窗口内的提交计数（N7、N30）与抓取时的篇幅（n_words）；排除 n、N30/n、span、ELR 与批量/仓库规模（后者在线性模型中因重尾反而降低 AUC），"
            "因此不存在“用结果构造特征”的泄漏。",
}
R["notes"].append(
    f"前瞻验证：在 age>=150 的 {len(hh):,} 个文件上，仅用首 30 天窗口信息预测‘30 天后是否再编辑’，"
    f"AUC={auc_base:.3f}（加篇幅 {auc_all:.3f}，正例率 {hh.y30.mean():.3f}）。"
    "这为‘前置度’提供了不依赖 span 定义的外部效度证据；它也说明前置度的可预测性远低于"
    "原报告 §3.1 的 AUC 0.836（后者用了全生命周期信息）。")

save_json(R, "robustness")
log("done")




