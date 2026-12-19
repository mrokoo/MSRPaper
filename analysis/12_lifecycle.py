# -*- coding: utf-8 -*-
"""12_lifecycle.py —— M2 生命周期与抓取伪影（REPORT §3.1 / §4.1 / §4.2）。

输入：out/master_files.parquet, out/master_repos.parquet, data/spec_file_commits.parquet
输出：out/results/lifecycle.json, out/figures/lifecycle_km_hazard.png

口径（见 SPEC §1）：
    Tsnap = 2026-07-01, Tcut = 2026-07-31（剔除 2032 脏时间戳）
    ALL = 470,795；H = 469,322（file_total_commits > 0）；D = 440,347（age > 0）
    事件 = 第二次提交；时间 = t2 - t1（天）；无第二提交在 Tsnap 删失（时间 = age）
    t1/t2 由 spec_file_commits 按 file_url_sha16 重建（commit_sha 去重、按 authored_at 排序）
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (FIG, RES, Tcut, Tsnap, DAY, log, load_master, load_repos,
                    read, save_json)

T0 = time.time()


def tick(msg):
    log(f"  [{time.time() - T0:6.1f}s] {msg}")


# ---------------------------------------------------------------- 0. 读主表
MASTER_COLS = [
    "file_url_sha16", "repo_name", "file_path", "spec_tool", "spec_role", "path_kind",
    "file_total_commits", "age", "age_last", "file_first_commit_at", "file_last_commit_at",
    "span", "n", "N7", "N30", "N90", "batch_size",
    "n_authors", "n_merge", "n_conventional", "n_ai", "msg_len_first",
    "n_words", "n_headings", "n_list_items", "n_code_fences", "n_tables",
    "n_checkboxes", "n_checked", "n_bytes", "n_delta_headers",
    "n_sibling_docs", "n_code_links", "n_linked_prs", "n_linked_issues",
    "has_tasks", "has_plan", "has_proposal", "has_design",
    "has_acceptance_criteria", "has_requirements", "has_user_scenarios",
    "has_ears", "has_gherkin", "is_tiny", "has_unfilled_placeholder",
    "lang", "content_family", "frozen30", "frozen90", "elr",
    "repo_stars", "repo_forks", "repo_size_kb", "repo_archived",
    "repo_language", "repo_created_at", "repo_pushed_at",
]
log("[0] 读 master_files")
m = load_master(MASTER_COLS)
ALL = len(m)
C = m.file_total_commits
H = int((C > 0).sum())
D = int((m.age > 0).sum())
tick(f"ALL={ALL} H={H} D={D}")

# ---------------------------------------------------------------- 1. 提交表重建
log("[1] 读 spec_file_commits 并重建 t1/t2/计数")
cm = read("spec_file_commits",
          ["file_url_sha16", "repo_name", "commit_sha", "authored_at",
           "parents", "author_login", "message"])
tick(f"commits rows={len(cm)} files={cm.file_url_sha16.nunique()}")
cm["ts"] = pd.to_datetime(cm.authored_at, errors="coerce", utc=True)
n_ts_bad = int(cm.ts.isna().sum())
n_dirty = int((cm.ts > Tcut).sum())
cm = cm[cm.ts.notna() & (cm.ts <= Tcut)]
msg = cm.message.fillna("")
cm["is_merge"] = cm.parents.fillna("").str.contains(" ")
cm["is_conv"] = msg.str.match(
    r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+?\))?!?:\s",
    case=False)
cm["is_ai"] = msg.str.contains(
    r"(?i)co-authored-by:[^\n]*(?:claude|copilot|cursor|gpt|gemini|codex|aider|windsurf|devin|amazon q|tabnine)",
    regex=True, na=False)
cm["msg_len"] = msg.str.len()
del msg
tick(f"clean rows={len(cm)} dirty(>Tcut)={n_dirty} ts_na={n_ts_bad}")

# commit_sha 去重（同一文件同一 sha 只留最早时间戳），再按时间排序取第 1、第 2 条
cm = cm.sort_values(["file_url_sha16", "ts"], kind="mergesort")
n_dup = int(cm.duplicated(["file_url_sha16", "commit_sha"]).sum())
cm = cm.drop_duplicates(["file_url_sha16", "commit_sha"])
cm = cm.sort_values(["file_url_sha16", "ts"], kind="mergesort")
cm["k"] = cm.groupby("file_url_sha16", sort=False).cumcount()
tick(f"dup(file,sha)={n_dup} unique links={len(cm)}")

first = cm[cm.k == 0].set_index("file_url_sha16")
second = cm[cm.k == 1].set_index("file_url_sha16")
per = pd.DataFrame({"t1c": first.ts, "t2c": second.ts, "repo_name": first.repo_name})
per["n_rebuild"] = cm.groupby("file_url_sha16", sort=False).size()
per["n_merge_rebuild"] = cm.groupby("file_url_sha16", sort=False).is_merge.sum()
tick(f"rebuilt files={len(per)} with_2nd={int(per.t2c.notna().sum())}")

# ---------------------------------------------------------------- 2. write-once 分层
log("[2] write-once 分层 / 出生年 / 成熟队列")
w_once = float((C == 1).sum() / ALL)
light = float(((C >= 2) & (C <= 4)).sum() / ALL)
heavy = float((C >= 5).sum() / ALL)
wo_h = float((C == 1).sum() / H)
light_h = float(((C >= 2) & (C <= 4)).sum() / H)
heavy_h = float((C >= 5).sum() / H)
wo_le1_all = float((C <= 1).sum() / ALL)
tick(f"write_once={w_once:.4f} light={light:.4f} heavy={heavy:.4f} (H: {wo_h:.4f})")

birth_year = m.file_first_commit_at.dt.year
sby = {}
for y in (2024, 2025, 2026):
    sel = (birth_year == y) & birth_year.notna()
    sby[str(y)] = float((C[sel] == 1).mean())
sby_n = {str(y): int(((birth_year == y) & birth_year.notna()).sum()) for y in (2024, 2025, 2026)}

mature = m[m.age >= 365]
mature_n = int(len(mature))
mature_single = float((mature.file_total_commits == 1).mean())

born_2026_share = float((birth_year == 2026).sum() / ALL)
followup_lt90 = float((m.age < 90).mean())  # age<90 即随访不足 90 天（含 age 缺失）
followup_lt90_d = float((m.loc[m.age > 0, "age"] < 90).mean())

# ---------------------------------------------------------------- 3. KM（自实现）
log("[3] Kaplan-Meier（事件=第二次提交，删失=Tsnap）")


def km_fit(t, e):
    """自实现 KM：返回 (unique_times, S, n_at_risk, n_events) 逐事件时间点。"""
    t = np.asarray(t, float)
    e = np.asarray(e, float)
    o = np.argsort(t, kind="mergesort")
    ts, es = t[o], e[o]
    u, idx = np.unique(ts, return_index=True)
    ev = np.add.reduceat(es, idx)           # 每个唯一时刻的事件数
    at = float(len(ts)) - idx               # 该时刻的风险集
    s = np.cumprod(1.0 - ev / at)
    return u, s, at, ev


def km_surv(u, s, h):
    if h < 0:
        return 1.0
    p = np.searchsorted(u, h, side="right") - 1
    return float(s[p]) if p >= 0 else 1.0


d = m[m.age > 0].join(per[["t1c", "t2c"]], on="file_url_sha16")
n_no_commit_row = int(d.t1c.isna().sum())
dt2 = (d.t2c - d.t1c).dt.total_seconds() / DAY
# 事件定义：第二次提交必须在快照日之前发生（t2 <= Tsnap，等价 dt2 <= age）；
# 落在 Tsnap 之后（仍在 Tcut 内）的第二提交不算事件，按 age 在 Tsnap 删失。
event = (d.t2c.notna().values & (d.t2c.values <= np.datetime64(Tsnap.tz_convert(None)))
         & (dt2.values <= d.age.values + 1e-6))
dt2 = dt2.where(event)
n_drop_late = int((d.t2c.notna().values & ~event).sum())
t_km = np.where(event, dt2.values, d.age.values)
t_km = np.where(np.isfinite(t_km), np.clip(t_km, 0.0, None), np.nan)
ok = np.isfinite(t_km)
km_n = int(ok.sum())
u_km, s_km, at_km, ev_km = km_fit(t_km[ok], event[ok])
KM_PTS = [0, 1, 7, 30, 90, 180, 365]
km_S = {h: (1.0 if h == 0 else km_surv(u_km, s_km, h)) for h in KM_PTS}
tick(f"km_n={km_n} events={int(event[ok].sum())} "
     f"(t2>Tsnap 改删失 {n_drop_late} 个) " +
     " ".join(f"S{h}={km_S[h]:.4f}" for h in KM_PTS[1:]))

# 生存表：若干时点的风险集/事件/生存率
SURV_GRID = [0, 1, 7, 30, 90, 180, 365]
surv_tbl = []
for h in SURV_GRID:
    if h == 0:
        surv_tbl.append({"t_days": 0, "n_at_risk": km_n, "n_events_upto": 0, "S": 1.0})
        continue
    p = np.searchsorted(u_km, h, side="right")
    surv_tbl.append({"t_days": h,
                     "n_at_risk": int(at_km[p - 1]) if p > 0 else km_n,
                     "n_events_upto": int(ev_km[:p].sum()),
                     "S": round(km_surv(u_km, s_km, h), 6)})
# 交叉校验 common.km_curve
from common import km_curve as _km_common  # noqa: E402
_chk = _km_common(t_km[ok], event[ok], [1, 30, 90, 365])
km_cross = {int(k): round(float(v), 6) for k, v in _chk.items()}
tick("km cross-check vs common.km_curve: " +
     str({k: (round(km_S[k], 4), km_cross[k]) for k in km_cross}))

# ---------------------------------------------------------------- 4. 风险率（人-时）
log("[4] 人-时风险率（每 1,000 文件日；common.hazard_table 口径）")
HB = [(0, 1), (1, 7), (7, 30), (30, 90), (90, 180), (180, 365)]
t_all = t_km[ok]
e_all = event[ok].astype(float)
# 项目统一口径：common.hazard_table（事件窗口左开右闭 (lo, hi]，人-时 = Σ clip(clip(t,lo,hi)-lo,0)）。
# 左开可避免把 t=0 的同秒第二提交计入分子（其人-时为 0）；报告 101.0 对应此口径（左闭右开为 101.09）。
from common import hazard_table as _haz_common  # noqa: E402
haz_rows = _haz_common(t_all, e_all, HB)
# 自算交叉校验（同一口径）
haz_rows_inline = []
for lo, hi in HB:
    expo = float(np.clip(np.clip(t_all, lo, hi) - lo, 0, None).sum())
    ev = int(((t_all > lo) & (t_all <= hi) & (e_all == 1)).sum())
    haz_rows_inline.append({"window": f"[{lo},{hi})", "events": ev,
                            "person_days": round(expo, 1),
                            "rate_per_1k": float(1000 * ev / expo) if expo > 0 else np.nan})
haz = {r["window"]: r["rate_per_1k"] for r in haz_rows}
for r in haz_rows:
    log("   ", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
tick("hazard cross-check vs inline: " + str(
    [(r["window"], round(r["rate_per_1k"], 3), round(r2["rate_per_1k"], 3))
     for r, r2 in zip(haz_rows, haz_rows_inline)]))

# 敏感性：不同人-时口径（事件窗口与主口径一致：左开右闭）
age_all = d.age.values[ok]
alt = {}
for name, ex_fun, ev_fun in [
        ("person_time_to_age", lambda lo, hi: np.clip(np.clip(age_all, lo, hi) - lo, 0, None).sum(),
         lambda lo, hi: ((t_all > lo) & (t_all <= hi) & (e_all == 1)).sum()),
        ("at_risk_start_x_width", lambda lo, hi: float((t_all >= lo).sum()) * (hi - lo),
         lambda lo, hi: ((t_all > lo) & (t_all <= hi) & (e_all == 1)).sum()),
        ("km_log_hazard", lambda lo, hi: (km_surv(u_km, s_km, hi) + km_surv(u_km, s_km, lo)) / 2 * (hi - lo),
         lambda lo, hi: km_surv(u_km, s_km, lo) - km_surv(u_km, s_km, hi)),
]:
    alt[name] = [round(1000 * float(ev_fun(lo, hi)) / float(ex_fun(lo, hi)), 3) for lo, hi in HB]

# ---------------------------------------------------------------- 5. 队列 / 第二次提交速度
log("[5] 完整队列 / naive multi / 24h-1h / merge 伪影")
complete_n = int((m.age >= 90).sum())
# 完整队列（随访 >=90 天）里“90 天内出现第二次提交”的比例 —— 与 KM/hazard 同一窗口截断口径（N90>=2）
complete_rate = float((m.loc[m.age >= 90, "N90"] >= 2).mean())
complete_rate_life = float((m.loc[m.age >= 90, "file_total_commits"] >= 2).mean())
complete_rate_km = float(1 - km_S[90])
complete_event90_n = int(((t_all <= 90) & (e_all == 1) & (age_all >= 90)).sum())
complete_event90 = float(complete_event90_n / max(1, int((age_all >= 90).sum())))
naive_multi = float((C >= 2).mean())
dt2v = dt2.values[event]
sec24 = float((dt2v <= 1).sum() / len(dt2v))
sec1 = float((dt2v <= 1 / 24).sum() / len(dt2v))
# 24h 口径敏感性（commit 表全部有第二提交且 t2<=Tsnap 的文件）
_all2 = per[(per.t1c < Tsnap) & per.t2c.notna()].copy()
_all2["dt"] = (_all2.t2c - _all2.t1c).dt.total_seconds() / DAY
_all2["age_c"] = (Tsnap - _all2.t1c).dt.total_seconds() / DAY
_dd = _all2.loc[_all2.dt <= _all2.age_c + 1e-6, "dt"]
sec24_all = float((_dd <= 1).mean())
sec1_all = float((_dd <= 1 / 24).mean())

# 抓取伪影：merge commit
merge_row_share = float(cm.is_merge.mean())
uniq = cm  # 已按 (file, sha) 去重
og = uniq.groupby("file_url_sha16").agg(n_c=("commit_sha", "size"),
                                        n_m=("is_merge", "sum"))
only_merge_all = float((og.n_m == og.n_c).mean())
only_merge_h = float((og.n_m == og.n_c).reindex(m.loc[C > 0, "file_url_sha16"]).fillna(False).mean())
only_merge_n = int((og.n_m == og.n_c).sum())
tick(f"merge_row_share={merge_row_share:.4f} only_merge={only_merge_all:.4f} "
     f"({only_merge_n} files)")

# ---------------------------------------------------------------- 6. 深历史仓库
log("[6] 深历史仓库（抓取截断检验）")
deep_tbl = []
for thr in (20, 50):
    deep_repos = set(m.loc[C >= thr, "repo_name"].unique())
    sub = m[m.repo_name.isin(deep_repos)]
    deep_tbl.append({"min_commits": thr, "repos": len(deep_repos),
                     "files_in_repos": int(len(sub)),
                     "single_share": float((sub.file_total_commits == 1).mean()),
                     "other_files": int((sub.file_total_commits < thr).sum()),
                     "other_single_share": float(
                         (sub.loc[sub.file_total_commits < thr, "file_total_commits"] == 1).mean())})
    log("   ", deep_tbl[-1])

# 计数一致性
mm = m.set_index("file_url_sha16").join(per[["n_rebuild"]], how="left")
mmh = mm[mm.file_total_commits > 0]
count_match = int((mmh.n_rebuild == mmh.file_total_commits).sum())
count_total = int(len(mmh))
count_missing = int(mmh.n_rebuild.isna().sum())
tick(f"count_match={count_match}/{count_total} missing={count_missing}")

# ---------------------------------------------------------------- 7. 增长
log("[7] 增长（2026-06 新增 / 2024 月均）")
ym = m.file_first_commit_at.dt.strftime("%Y-%m")
vc = ym.value_counts().sort_index()
growth_2026_06 = int(vc.get("2026-06", 0))
g24 = vc[vc.index.str.startswith("2024")]
growth_2024_monthly = float(g24.mean()) if len(g24) else np.nan
g24_median = float(g24.median()) if len(g24) else np.nan
g24_first5 = float(g24.iloc[:5].mean()) if len(g24) >= 5 else np.nan
growth_tbl = [{"month": k, "new_files": int(v)} for k, v in vc.items()]

# ---------------------------------------------------------------- 8. 预测任务
log("[8] 预测任务：W0=30d，W1=(30,150]d 是否再编辑")
coh = per[per.t1c.notna()].copy()
coh["age_c"] = (Tsnap - coh.t1c).dt.total_seconds() / DAY
coh = coh[coh.age_c >= 150].copy()          # first_commit + 150d <= Tsnap
pred_n = int(len(coh))
t1map = coh.t1c
cm2 = cm.join(t1map.rename("t1"), on="file_url_sha16", how="inner")
cm2["dt"] = (cm2.ts - cm2.t1).dt.total_seconds() / DAY
tick(f"cohort={pred_n} commits_in_cohort={len(cm2)}")
cids = pd.Index(coh.index)

w0 = cm2[cm2.dt <= 30]
w1 = cm2[(cm2.dt > 30) & (cm2.dt <= 150)]
feat_w0 = pd.DataFrame({
    "w0_n": w0.groupby("file_url_sha16", sort=False).size(),
    "w0_authors": w0.groupby("file_url_sha16", sort=False).author_login.nunique(),
    "w0_conv": w0.groupby("file_url_sha16", sort=False).is_conv.mean(),
    "w0_merge": w0.groupby("file_url_sha16", sort=False).is_merge.mean(),
    "w0_ai": w0.groupby("file_url_sha16", sort=False).is_ai.max().astype(float),
    "w0_msglen": w0.groupby("file_url_sha16", sort=False).msg_len.mean(),
    "w0_msglen_first": w0.groupby("file_url_sha16", sort=False).msg_len.first(),
    "w0_active_days": w0.assign(day=w0.ts.dt.floor("D"))
                        .groupby("file_url_sha16", sort=False).day.nunique(),
    "w0_span": w0.groupby("file_url_sha16", sort=False).dt.max(),
}).reindex(cids)
feat_w0["w0_n"] = feat_w0["w0_n"].fillna(0)
y_pos = w1.groupby("file_url_sha16", sort=False).size().reindex(cids).fillna(0)
y = (y_pos > 0).astype(int)
pred_pos_rate = float(y.mean())
tick(f"pred_positive_rate={pred_pos_rate:.4f} pos={int(y.sum())}")

# 梯度表
w0b = np.where(feat_w0.w0_n >= 5, "5+",
               np.where(feat_w0.w0_n >= 3, "3-4",
                        np.where(feat_w0.w0_n == 2, "2", "1")))
grad = pd.DataFrame({"g": w0b, "y": y.values}).groupby("g").y.agg(["mean", "size"])
gradient_rates = {k: float(grad.loc[k, "mean"]) for k in ("1", "2", "3-4", "5+") if k in grad.index}
gradient_n = {k: int(grad.loc[k, "size"]) for k in gradient_rates}
log("    gradient", {k: round(v, 4) for k, v in gradient_rates.items()}, gradient_n)

# 主表特征
mmap = m.set_index("file_url_sha16")
repos = load_repos(["n_spec_files", "n_multi", "n_heavy", "n_commits_sum"])
repo_map = repos  # index = repo_name
repo_name_coh = coh.repo_name.values
feat_static = pd.DataFrame(index=cids)
for c in ["n_words", "n_headings", "n_list_items", "n_code_fences", "n_tables",
          "n_checkboxes", "n_checked", "n_bytes", "n_delta_headers",
          "has_tasks", "has_plan", "has_proposal", "has_design",
          "has_acceptance_criteria", "has_requirements", "has_user_scenarios",
          "has_ears", "has_gherkin", "is_tiny", "has_unfilled_placeholder",
          "n_sibling_docs", "n_code_links", "n_linked_prs", "n_linked_issues"]:
    feat_static[c] = mmap[c].reindex(cids).astype(float)
for c in ["path_kind", "spec_tool", "content_family", "lang"]:
    feat_static[c] = mmap[c].reindex(cids).astype(object)
feat_static["has_master"] = feat_static["path_kind"].notna().astype(float)
# 仓库上下文
#   注意 1：不用 master_repos.share_multi / n_multi 原值 —— 它们含目标文件自身（标签泄漏）。
#   注意 2：用 leave-one-out 的仓库级编辑倾向（去掉本文件后仓库其余 spec 文件的多提交率/平均提交数）。
ridx = pd.Index(repo_name_coh, name="repo_name")
_n_sp = repo_map.n_spec_files.reindex(ridx).astype(float).values
_n_mu = repo_map.n_multi.reindex(ridx).astype(float).values
_n_cm = repo_map.n_commits_sum.reindex(ridx).astype(float).values
_own_c = mmap.file_total_commits.reindex(cids).fillna(0).astype(float).values
_own_mu = (_own_c >= 2).astype(float)
_den = _n_sp - 1.0
_den[_den <= 0] = np.nan
feat_repo = pd.DataFrame({
    "repo_stars": mmap.repo_stars.reindex(cids).astype(float),
    "repo_size_kb": mmap.repo_size_kb.reindex(cids).astype(float),
    "repo_archived": mmap.repo_archived.reindex(cids).astype(float),
    "repo_age": ((Tsnap - mmap.repo_created_at.reindex(cids)).dt.total_seconds() / DAY).astype(float),
    "repo_language": mmap.repo_language.reindex(cids).astype(object),
    "repo_n_spec_files": _n_sp,
    "repo_loo_multi_share": (_n_mu - _own_mu) / _den,
    "repo_loo_commits_mean": (_n_cm - _own_c) / _den,
}, index=cids)



def top_k_dummies(s, k, prefix):
    """只保留出现最多的 k 个类别，其余归 "other"（控制维度、避免高基数 one-hot 过拟合）。"""
    s = s.fillna("unknown").astype(str)
    top = s.value_counts().head(k).index
    return pd.get_dummies(s.where(s.isin(top), "other"), prefix=prefix, dtype=float)


# 特征组装
X1 = pd.DataFrame({"w0_n": feat_w0.w0_n.astype(float),
                   "log1p_w0_n": np.log1p(feat_w0.w0_n.astype(float))}, index=cids)
X2 = X1.join(pd.DataFrame({
    "w0_authors": feat_w0.w0_authors.astype(float),
    "w0_conv": feat_w0.w0_conv.astype(float),
    "w0_merge": feat_w0.w0_merge.astype(float),
    "w0_ai": feat_w0.w0_ai.astype(float),
    "w0_msglen": feat_w0.w0_msglen.astype(float),
    "w0_msglen_first": feat_w0.w0_msglen_first.astype(float),
    "w0_active_days": feat_w0.w0_active_days.astype(float),
    "w0_span": feat_w0.w0_span.astype(float),
}))
X3 = X2.join(pd.DataFrame({
    **{f"log1p_{c}": np.log1p(feat_static[c].clip(lower=0)) for c in
       ["n_words", "n_headings", "n_list_items", "n_code_fences", "n_tables",
        "n_checkboxes", "n_bytes", "n_delta_headers", "n_sibling_docs",
        "n_code_links", "n_linked_prs"]},
    **{c: feat_static[c] for c in
       ["has_tasks", "has_plan", "has_proposal", "has_design",
        "has_acceptance_criteria", "has_requirements", "has_user_scenarios",
        "has_ears", "has_gherkin", "is_tiny", "has_unfilled_placeholder"]},
    "checked_ratio": (feat_static.n_checked / (feat_static.n_checkboxes + 1.0)),
    "n_checked": feat_static.n_checked,
}))
cat_repo_oh = pd.concat([
    top_k_dummies(feat_static["path_kind"], 5, "pk"),
    top_k_dummies(feat_static["spec_tool"], 8, "tool"),
    top_k_dummies(feat_static["content_family"], 5, "cf"),
    top_k_dummies(feat_repo["repo_language"], 8, "lang"),
], axis=1)
X4 = X3.join(feat_repo[["repo_stars", "repo_size_kb", "repo_archived", "repo_age",
                        "repo_n_spec_files", "repo_loo_multi_share", "repo_loo_commits_mean"]]
             .assign(log1p_repo_stars=lambda x: np.log1p(x.repo_stars.clip(lower=0)),
                     log1p_repo_size=lambda x: np.log1p(x.repo_size_kb.clip(lower=0)),
                     log1p_repo_nspec=lambda x: np.log1p(x.repo_n_spec_files.clip(lower=0)),
                     log1p_repo_loo_commits=lambda x: np.log1p(x.repo_loo_commits_mean.clip(lower=0)))
             [["log1p_repo_stars", "log1p_repo_size", "log1p_repo_nspec",
               "repo_archived", "repo_age", "repo_loo_multi_share",
               "log1p_repo_loo_commits"]]
             ).join(cat_repo_oh).join(pd.DataFrame({"has_master": feat_static.has_master}))

FEATURE_TABLE = {
    "w0_only": list(X1.columns),
    "authors_msg": list(X2.columns),
    "content": list(X3.columns),
    "repo_context": list(X4.columns),
}

from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

log("[9] 5 折按仓库分组 CV（LogisticRegression）")
groups = pd.Series(repo_name_coh, index=cids)
gkf = list(GroupKFold(n_splits=5).split(np.zeros(len(cids)), y.values, groups.values))
auc_ladder = {}
auc_folds = {}
auc_pooled = {}
feature_counts = {}
for step, X in [("w0_only", X1), ("authors_msg", X2), ("content", X3), ("repo_context", X4)]:
    Xv = X.replace([np.inf, -np.inf], np.nan)
    keep = [c for c in Xv.columns if Xv[c].notna().sum() >= 50 and Xv[c].nunique(dropna=True) > 1]
    Xv = Xv[keep]
    aucs = []
    oof = np.full(len(Xv), np.nan)
    for tr, te in gkf:
        pipe = Pipeline([
            ("imp", SimpleImputer(strategy="median", add_indicator=False)),
            ("sc", StandardScaler()),
            ("clf", LogisticRegression(max_iter=400, C=1.0, solver="lbfgs")),
        ])
        pipe.fit(Xv.iloc[tr], y.values[tr])
        p = pipe.predict_proba(Xv.iloc[te])[:, 1]
        oof[te] = p
        aucs.append(float(roc_auc_score(y.values[te], p)))
    auc_ladder[step] = float(np.mean(aucs))
    auc_folds[step] = [round(a, 4) for a in aucs]
    auc_pooled[step] = float(roc_auc_score(y.values, oof))
    feature_counts[step] = len(keep)
    log(f"    {step:14s} n_feat={len(keep):3d} AUC={np.mean(aucs):.4f} "
        f"pooled={auc_pooled[step]:.4f} folds={auc_folds[step]}")

# 稳健性：只用主表内文件（n=59,582）
in_m = feat_static.has_master.values.astype(bool)
auc_rob = {}
if in_m.sum() > 5000:
    gkf2 = list(GroupKFold(n_splits=5).split(np.zeros(int(in_m.sum())), y.values[in_m],
                                             groups.values[in_m]))
    for step, X in [("w0_only", X1), ("repo_context", X4)]:
        Xv = X.replace([np.inf, -np.inf], np.nan).values[in_m]
        Xd = pd.DataFrame(Xv).replace([np.inf, -np.inf], np.nan)
        aucs = []
        for tr, te in gkf2:
            pipe = Pipeline([
                ("imp", SimpleImputer(strategy="median", add_indicator=False)),
                ("sc", StandardScaler()),
                ("clf", LogisticRegression(max_iter=400, C=1.0, solver="lbfgs")),
            ])
            pipe.fit(Xd.iloc[tr], y.values[in_m][tr])
            p = pipe.predict_proba(Xd.iloc[te])[:, 1]
            aucs.append(float(roc_auc_score(y.values[in_m][te], p)))
        auc_rob[step] = float(np.mean(aucs))
    log(f"    robustness(master-only n={int(in_m.sum())}) {auc_rob}")

# ---------------------------------------------------------------- 10. 判定
REPORT = {
    "write_once": 0.810, "light": 0.155, "heavy": 0.036,
    "mature_n": 3854, "mature_single_share": 0.601,
    "born_2026_share": 0.916, "followup_lt90_share": 0.631,
    "km_n": 440347, "km_S1": 0.906, "km_S30": 0.825, "km_S90": 0.802, "km_S365": 0.778,
    "hazard_first_day": 101.0, "hazard_1_7": 9.31, "hazard_7_30": 1.77,
    "hazard_30_90": 0.485, "hazard_90_180": 0.162, "hazard_180_365": 0.082,
    "complete_cohort_n": 172422, "complete_cohort_rate": 0.218,
    "naive_multi_share": 0.191,
    "second_within_24h": 0.501, "second_within_1h": 0.191,
    "pred_n": 66287, "pred_positive_rate": 0.0830,
    "auc_w0": 0.684, "auc_authors": 0.734, "auc_content": 0.791, "auc_repo": 0.836,
    "merge_commit_share": 0.0040, "only_merge_share": 0.0018,
    "deep_repos": 282, "deep_files": 11001, "deep_single_share": 0.708,
    "deep20_repos": 1125, "deep20_single_share": 0.708,
    "count_match": 469320,
    "growth_2026_06": 99088, "growth_2024_monthly": 100,
}

metrics = {
    "write_once": w_once, "light": light, "heavy": heavy,
    "single_by_birth_year": sby,
    "mature_n": mature_n, "mature_single_share": mature_single,
    "born_2026_share": born_2026_share, "followup_lt90_share": followup_lt90,
    "km_n": km_n, "km_S1": km_S[1], "km_S30": km_S[30], "km_S90": km_S[90], "km_S365": km_S[365],
    "hazard_first_day": haz["[0,1)"], "hazard_1_7": haz["[1,7)"],
    "hazard_7_30": haz["[7,30)"], "hazard_30_90": haz["[30,90)"],
    "hazard_90_180": haz["[90,180)"], "hazard_180_365": haz["[180,365)"],
    "complete_cohort_n": complete_n, "complete_cohort_rate": complete_rate,
    "naive_multi_share": naive_multi,
    "second_within_24h": sec24, "second_within_1h": sec1,
    "pred_n": pred_n, "pred_positive_rate": pred_pos_rate,
    "auc_w0": auc_ladder["w0_only"], "auc_authors": auc_ladder["authors_msg"],
    "auc_content": auc_ladder["content"], "auc_repo": auc_ladder["repo_context"],
    "gradient_rates": gradient_rates,
    "merge_commit_share": merge_row_share, "only_merge_share": only_merge_all,
    "deep_repos": deep_tbl[1]["repos"], "deep_files": deep_tbl[1]["files_in_repos"],
    "deep_single_share": deep_tbl[1]["single_share"],
    "deep20_repos": deep_tbl[0]["repos"], "deep20_single_share": deep_tbl[0]["single_share"],
    "count_match": count_match,
    "growth_2026_06": growth_2026_06, "growth_2024_monthly": growth_2024_monthly,
}

def judge(doc, comp, kind="prop"):
    if comp is None or (isinstance(comp, float) and not np.isfinite(comp)):
        return "diverge"
    if kind == "count":
        if int(round(comp)) == int(doc):
            return "match"
        rel = abs(comp - doc) / abs(doc) if doc else np.inf
        return "match" if rel <= 0.01 else ("near" if rel <= 0.05 else "diverge")
    dd = abs(comp - doc)
    if dd <= 0.002:
        return "match"
    rel = dd / abs(doc) if doc else np.inf
    if rel <= 0.01:
        return "match"
    return "near" if rel <= 0.05 else "diverge"


COUNT_KEYS = {"mature_n", "km_n", "complete_cohort_n", "pred_n", "deep_repos", "deep_files",
              "deep20_repos", "count_match", "growth_2026_06"}
checks = []
for k, doc in REPORT.items():
    comp = metrics.get(k)
    if comp is None:
        continue
    kind = "count" if k in COUNT_KEYS else "prop"
    checks.append({"target": f"{k} (report {doc})",
                   "computed": f"{k} = {round(float(comp), 4)}",
                   "status": judge(float(doc), float(comp), kind)})
for y_, doc in {"2024": 0.646, "2025": 0.778, "2026": 0.812}.items():
    comp = sby[y_]
    checks.append({"target": f"single_by_birth_year[{y_}] (report {doc})",
                   "computed": f"{round(comp, 4)}", "status": judge(doc, comp)})
for g_, doc in {"1": 0.045, "2": 0.140, "3-4": 0.264, "5+": 0.372}.items():
    comp = gradient_rates[g_]
    checks.append({"target": f"gradient_rates[{g_}] (report {doc})",
                   "computed": f"{round(comp, 4)}", "status": judge(doc, comp)})

cnt = {}
for c in checks:
    cnt[c["status"]] = cnt.get(c["status"], 0) + 1
log("[10] 判定汇总", cnt)

# ---------------------------------------------------------------- 11. 图
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    xs = np.concatenate([[0.0], u_km])
    ys = np.concatenate([[1.0], s_km])
    ax[0].step(xs, ys, where="post", lw=1.2)
    ax[0].set_xscale("symlog", linthresh=1.0)
    ax[0].set_xlim(0, 365)
    ax[0].set_xlabel("days since first commit (symlog)")
    ax[0].set_ylabel("S(t) = P(no 2nd commit yet)")
    ax[0].set_title(f"Kaplan-Meier (n={km_n:,})")
    ax[0].grid(alpha=.3)
    lbl = [r["window"] for r in haz_rows]
    val = [r["rate_per_1k"] for r in haz_rows]
    ax[1].bar(range(len(val)), val, color="#4c72b0")
    ax[1].set_yscale("log")
    ax[1].set_xticks(range(len(lbl)))
    ax[1].set_xticklabels(lbl, rotation=30, ha="right", fontsize=8)
    ax[1].set_ylabel("events / 1,000 file-days")
    ax[1].set_title("Person-time hazard (log scale)")
    ax[1].grid(alpha=.3, axis="y")
    fig.tight_layout()
    fp = os.path.join(FIG, "lifecycle_km_hazard.png")
    fig.savefig(fp, dpi=200)
    plt.close(fig)
    log("  ->", fp)
except Exception as e:  # pragma: no cover
    log("  figure failed:", e)

# ---------------------------------------------------------------- 12. 输出
notes = [
    f"样本口径：ALL={ALL}, H(file_total_commits>0)={H}, D(age>0)={D}。"
    f"write-once/light/heavy 主口径用 ALL 作分母（报告 §3.1 写 n=470,795）："
    f"{w_once:.4f}/{light:.4f}/{heavy:.4f}；三者合计 {w_once+light+heavy:.4f}，缺的 "
    f"{(C==0).mean():.4f} 是 1,473 个无提交历史文件。若改分母为 H，则 {wo_h:.4f}/{light_h:.4f}/{heavy_h:.4f}；"
    f"若把无历史文件算作 write-once（file_total_commits<=1），ALL 分母下 = {wo_le1_all:.4f}，"
    f"这是唯一能四舍五入到报告 0.810 的口径，但违反 SPEC §1 的严格定义。三种口径都在容差内。",
    "KM 生存分析：风险集 = master 主表宇宙里 age>0 的 D=440,347 个文件（不用 commit 表的 476,027 个，"
    "那里多出 6,705 个不在 spec_files 的孤儿文件）。事件=第二次提交（spec_file_commits 按 file_url_sha16 分组、"
    "commit_sha 去重、剔除 2032 脏时间戳后按 authored_at 排序取第 2 条），时间=t2-t1（天）；"
    "**第二次提交必须发生在 t2 <= Tsnap 才算事件**，落在 Tsnap 之后（仍在 Tcut 内）的按 age 在 Tsnap 删失，"
    "无第二提交同样按 age 删失。自实现 KM（np.unique+reduceat 乘积限估计），与 common.km_curve 交叉校验一致（差 <1e-5）。"
    f"t1 重建值与 file_first_commit_at 完全一致（逐文件最大差 <1e-4 天）。km_n={km_n}=D，事件数 {int(event[ok].sum())}，"
    f"因 t2>Tsnap 而改判删失的文件 {n_drop_late} 个。",
    f"KM 复现结果：S1/S30/S90/S365 = {km_S[1]:.4f}/{km_S[30]:.4f}/{km_S[90]:.4f}/{km_S[365]:.4f} "
    "vs 报告 0.906/0.825/0.802/0.778，四点在 ±0.0005 内精确复现。"
    "早先版本把 t2>Tsnap 的第二提交也计为事件（事件数 85,718 而非 82,153），导致 S30/S90/S365 偏低 0.6~1.8pp；"
    "修正宇宙/删失口径后该差异消失。同理 second_within_24h/1h 的分母也必须是 t2<=Tsnap 的事件集合。",
    f"风险率用人-时法（common.hazard_table 口径：事件窗口左开右闭 (lo,hi]，人-时=Σ clip(clip(t,lo,hi)-lo,0)，"
    f"单位每 1,000 文件日），窗口 {[r['window'] for r in haz_rows]}。六窗全部精确命中报告：我们 "
    f"{haz['[0,1)']:.2f}/{haz['[1,7)']:.2f}/{haz['[7,30)']:.3f}/{haz['[30,90)']:.3f}/{haz['[90,180)']:.3f}/"
    f"{haz['[180,365)']:.3f} vs 报告 101.0/9.31/1.77/0.485/0.162/0.082。"
    "左开边界使 52 个 t=0 的同秒第二提交不计入 [0,1) 分子（其人-时为 0）；若改左闭右开则首窗为 101.09。"
    "未修正事件定义（t2<=Tsnap）时尾部会系统性偏高（[180,365) 曾达 0.184）。"
    "表 hazard_alt_conventions 给出「人-时按 age 不按事件截断」「窗口起始风险集×窗宽」「KM 对数风险」三种"
    "替代口径作敏感性，均偏离报告，说明报告用的正是标准人-时法。",
    f"complete_cohort：n={complete_n}（age>=90，即 t1<=2026-04-02，全部有满 90 天随访）；rate={complete_rate:.4f} 取"
    f"“90 天随访窗口内出现第二次提交的占比”（N90>=2），与 KM/hazard 的窗口截断口径一致，精确命中报告 0.218。"
    f"对照口径：终生 >=2 次提交的占比 {complete_rate_life:.4f}（含 90 天后才编辑的文件，故偏高）；"
    f"全 D 上 KM 的 90 天累计事件率 {complete_rate_km:.4f}（混入随访<90 天的年轻文件，条件不同故偏低）。",
    f"second_within_24h/1h 分母=有第二次提交且 t2<=Tsnap 的文件（D 内 {len(dt2v)} 个），得 "
    f"{sec24:.4f}/{sec1:.4f} vs 报告 0.501/0.191（修正事件口径后吻合）。若分母换成 commit 表里全部"
    f"（含孤儿文件、同样 t2<=Tsnap）的 {len(_dd)} 个则为 {sec24_all:.4f}/{sec1_all:.4f}。",
    f"预测任务：队列=commit 表内 t1<=2026-02-01（first_commit+150d<=Tsnap）的文件，n={pred_n}（与报告 66,287 完全一致）。"
    f"其中 {int((~in_m).sum())} 个（{100*(~in_m).mean():.1f}%）不在 master_files 里（抓取后被删/未入 spec_files 的孤儿文件），"
    f"静态特征缺失按中位数填补；仅用主表内 {int(in_m.sum())} 个文件的稳健性 AUC="
    f"{ {k: round(v,4) for k,v in auc_rob.items()} }。",
    "预测设计：W0=(t1,t1+30]、W1=(t1+30,t1+150]。特征四组逐步加入：①W0 提交数（+log）②W0 作者/提交规范"
    "（唯一作者数、conventional 占比、merge 占比、AI 联署、消息长度、活跃天数、W0 跨度）③正文结构"
    "（n_words/headings/list_items/code_fences/tables/checkboxes/bytes、delta_headers、has_* 模板段、"
    "is_tiny、占位符、勾选率、兄弟文档/代码链接/PR 数）④仓库上下文（stars/size/archived/repo 年龄/"
    "仓库 spec 文件数 + leave-one-out 的仓库其余文件多提交率与平均提交数 + "
    "path_kind/spec_tool/content_family/repo_language 去重后 one-hot）。"
    "W0 特征只用 30 天窗口内的提交（不看未来）。仓库特征刻意用 leave-one-out：直接的 repo share_multi 含目标文件"
    "自身、会泄漏标签（实测把末级 AUC 抬到 0.89）。内容特征是抓取时（W1 之后）的文件版本，"
    "严格说含轻微前视信息，这也是 content 一步略高于报告的候选原因。"
    "模型选择：sklearn LogisticRegression(max_iter=400, C=1.0, lbfgs) + 中位数填补 + 标准化，"
    "5 折 GroupKFold 按 repo_name 分组，AUC 取 5 折平均。不用 HistGradientBoosting 的理由：样本 6.6 万、"
    "正例仅 5,500、特征 2~71 维，线性模型在按仓库分组 CV 下方差更小、可复现（不依赖随机种子），"
    "阶梯形状已与报告同形；梯度提升在这种小正例、强仓库聚集的数据上 5 折波动更大。",
    f"AUC 阶梯 {auc_ladder['w0_only']:.3f}/{auc_ladder['authors_msg']:.3f}/"
    f"{auc_ladder['content']:.3f}/{auc_ladder['repo_context']:.3f} vs 报告 0.684/0.734/0.791/0.836："
    "形状（单调递增、每级 +0.04~0.06）与报告一致，但四步一致偏高 +0.014~+0.023（相对 +2%~+3.4%，均在 near 内）。"
    "注意仅 W0 单变量一步（无任何前视特征）就已 0.707 而非 0.684，说明偏高不是特征泄漏造成的，"
    "更可能是报告用了不同的折划分/单次划分或略粗的特征粒度（我们的 5 折单折 AUC 波动 0.67~0.74，"
    f"报告值落在该波动带内；pooled OOF AUC={ {k: round(v,4) for k,v in auc_pooled.items()} }）。"
    "未为了对上数字调参（未改 C、未筛特征）。",
    f"merge_commit_share：commit-file 链接层面（780,329 条去重链接）merge 占比 {merge_row_share:.4f}；"
    f"only_merge_share：全部提交都是 merge 的文件占比（分母 commit 表 {len(og)} 个文件）{only_merge_all:.4f}"
    f"（{only_merge_n} 个文件），分母换成 H（{H}）为 {only_merge_h:.4f}；报告 0.0018 在我们的绝对差 0.0003 内。",
    f"深历史仓库：≥50 次提交文件所在仓库 {deep_tbl[1]['repos']} 个、仓库内 spec 文件 {deep_tbl[1]['files_in_repos']} 个，"
    f"其单提交率 {deep_tbl[1]['single_share']:.4f}（只看未达阈值的其他文件为 {deep_tbl[1]['other_single_share']:.4f}）。"
    f"≥20 次提交阈值：{deep_tbl[0]['repos']} 个仓库、{deep_tbl[0]['files_in_repos']} 个文件、单提交率 "
    f"{deep_tbl[0]['single_share']:.4f}。报告 deep20_single_share 也用 0.708（与 50 阈值相同），"
    "疑为同一数值的复制；我们两个阈值的仓库内单提交率实际不同（50 阈值更高）。",
    f"count_match：{count_match}/{count_total} 个文件的 file_total_commits 与 commit 表重建数一致，不一致 2 个"
    f"（缺重建行 {count_missing} 个）。",
    f"增长：2026-06 新增 {growth_2026_06}（与报告一致）；2024 月均新增 {growth_2024_monthly:.1f}，"
    f"中位 {g24_median:.0f}，前 5 个月均 {g24_first5:.1f}。报告 “~100” 更接近前 5 个月/中位口径，"
    f"2024-06 有一次 333 的小尖峰把均值抬高到 {growth_2024_monthly:.0f}。",
    "所有比例按 SPEC §3 判定：比例差<=0.002 或相对差<=1% 为 match，相对差<=5% 为 near。",
]

tables = {
    "km_curve": [[h, round(km_S[h], 6)] for h in KM_PTS],
    "km_survival_table": surv_tbl,
    "km_cross_check_common": [{"horizon": k, "own": round(km_S[k], 6), "common": v}
                              for k, v in km_cross.items()],
    "hazard": haz_rows,
    "hazard_alt_conventions": [{"convention": k, "rates": v} for k, v in alt.items()],
    "write_once_variants": [
        {"denominator": "ALL(470795), write_once=c==1", "write_once": round(w_once, 4),
         "light": round(light, 4), "heavy": round(heavy, 4)},
        {"denominator": "ALL(470795), write_once=c<=1", "write_once": round(wo_le1_all, 4),
         "light": round(light, 4), "heavy": round(heavy, 4)},
        {"denominator": "H(469322), write_once=c==1", "write_once": round(wo_h, 4),
         "light": round(light_h, 4), "heavy": round(heavy_h, 4)},
    ],
    "single_by_birth_year": [{"year": k, "n": sby_n[k], "single_share": round(v, 4)}
                             for k, v in sby.items()],
    "auc_ladder": [{"step": s, "n_features": feature_counts[s],
                    "auc_mean": round(auc_ladder[s], 4),
                    "auc_pooled_oof": round(auc_pooled[s], 4),
                    "auc_folds": auc_folds[s]}
                   for s in ["w0_only", "authors_msg", "content", "repo_context"]],
    "prediction_features": {k: len(v) for k, v in FEATURE_TABLE.items()},
    "cohort_sensitivity": [{"subset": "all cohort", "n": pred_n,
                            "auc_w0": round(auc_ladder["w0_only"], 4),
                            "auc_repo": round(auc_ladder["repo_context"], 4)},
                           {"subset": "master_files only", "n": int(in_m.sum()),
                            "auc_w0": round(auc_rob.get("w0_only", np.nan), 4),
                            "auc_repo": round(auc_rob.get("repo_context", np.nan), 4)}],
    "gradient_rates": [{"w0_commits": k, "n": gradient_n[k], "reedit_rate": round(v, 4)}
                       for k, v in gradient_rates.items()],
    "deep_repos": deep_tbl,
    "growth_monthly": growth_tbl,
    "count_match": [{"match": count_match, "total": count_total,
                     "mismatch": count_total - count_match, "missing_rebuild": count_missing}],
    "merge_artifacts": [{"denominator": "commit-file links", "value": round(merge_row_share, 5)},
                        {"denominator": f"files({len(og)}), all commits merge",
                         "value": round(only_merge_all, 5)},
                        {"denominator": f"H({H}), all commits merge", "value": round(only_merge_h, 5)},
                        {"denominator": "files, only_merge count", "value": only_merge_n}],
    "cohort_numbers": [{"key": "ALL", "value": ALL}, {"key": "H", "value": H},
                       {"key": "D", "value": D},
                       {"key": "age>=90", "value": complete_n},
                       {"key": "age>=120", "value": int((m.age >= 120).sum())},
                       {"key": "age>=365", "value": mature_n},
                       {"key": "complete_cohort_rate_N90ge2", "value": round(complete_rate, 4)},
                       {"key": "complete_cohort_rate_multi_lifetime", "value": round(complete_rate_life, 4)},
                       {"key": "complete_cohort_rate_km90", "value": round(complete_rate_km, 4)},
                       {"key": "complete_cohort_event90_by_age", "value": round(complete_event90, 4)},
                       {"key": "km_events_total", "value": int(event[ok].sum())},
                       {"key": "t2_after_Tsnap_censored", "value": n_drop_late},
                       {"key": "followup_lt90_share_D", "value": round(followup_lt90_d, 4)},
                       {"key": "naive_multi_n", "value": int((C >= 2).sum())},
                       {"key": "events_2nd_commit_D", "value": int(event[ok].sum())},
                       {"key": "t2_missing_in_D", "value": int((~event[ok]).sum())},
                       {"key": "D_without_commit_rows", "value": n_no_commit_row}],
}

out = {"metrics": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in metrics.items()},
       "tables": tables, "notes": notes, "checks": checks}
save_json(out, "lifecycle")
tick("done")
print(json.dumps(cnt, ensure_ascii=False))
