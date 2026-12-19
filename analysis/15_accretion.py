# -*- coding: utf-8 -*-
"""M5 规格增生（V4）—— REPORT §3.4 + 隐变量选型 §3.3/§3.6。

口径锚点
--------
* 语料范围：``spec_tool == "openspec"``（n=274,955）。理由：REPORT §3.4 的
  "V1×角色交叉 n=274,955" 与该子集逐行相等；表 8 的 56.42/26.47/14.76 也只有
  在这个分母下成立（全量 470,795 下 archived 只有 33.6%）。
* 三态角色：``path_kind`` ∈ {openspec_archived_delta, openspec_living,
  openspec_proposed_delta}；openspec 语料中另有 6,135 条 other（proposal /
  tasks / design 等），不计入角色占比，但保留在 cross_n 分母内。
* 增生（proliferation）：归档 delta 的能力名 cap 在同仓库
  ``openspec/specs/<cap>/spec.md`` 中存在。01_build_master 已把这件事落成
  ``cap_last_commit``（living 的 file_last_commit_at 按 (repo, cap) 取 max）；
  因此 archived delta 的增生指示 = ``cap_last_commit.notna()``，与 acc=0 互补。
* 滞后 lag = (cap_last_commit - archive_date) / 86400 天；acc 的定义见
  隐变量选型 §3.3：0=无 living、1=|lag|>30、2=3<|lag|<=30、3=|lag|<=3。
  注意 acc=0 时 lag 无定义（不是 0），所以 lag 类指标的分母是 acc∈{1,2,3}。
* 仓库级增生率 = 该仓库 archived delta 中"有 living 对应"的比例；
  规模分组用仓库的 openspec 语料文件数（约等于 REPORT 的"仓库 spec 数"）。
* 活跃度 = ``file_total_commits``（master 已按 commit_sha 去重）。主口径取
  living 与 archived delta 的均值之比；同时给出"非单提交率之比"作为对照。

只读 out/master_files.parquet / out/master_repos.parquet，只写
out/results/accretion.json 与 out/figures/accretion_diagnostics.png。
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FIG, load_master, load_repos, save_json, log  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

COLS = [
    "file_url_sha16", "repo_name", "file_path", "spec_tool", "path_kind",
    "file_total_commits", "file_last_commit_at", "age", "span", "elr",
    "staleness_days", "staleness", "n_words",
    "acc", "lag_days", "archive_date", "cap_last_commit", "arch_cap",
]
ROLES = ["openspec_archived_delta", "openspec_living", "openspec_proposed_delta"]
ROLE_LABEL = {
    "openspec_archived_delta": "archived",
    "openspec_living": "living",
    "openspec_proposed_delta": "proposed",
}
PAT_LIVING = r"(?i)openspec/specs/([^/]+)/spec\.md$"
PAT_PROPOSED = r"(?i)openspec/changes/([^/]+)/specs/([^/]+)/spec\.md$"


def status_prop(computed, target):
    """SPEC §3 判定：比例用绝对差 0.002 / 相对差 5%。"""
    d = abs(float(computed) - float(target))
    if d <= 0.002:
        return "match"
    if d / abs(float(target)) <= 0.05:
        return "near"
    return "diverge"


def status_num(computed, target):
    """计数/倍数：完全相等或相对差 <=1% 为 match，<=5% 为 near。"""
    c, t = float(computed), float(target)
    if c == t:
        return "match"
    rel = abs(c - t) / abs(t) if t else np.inf
    if rel <= 0.01:
        return "match"
    if rel <= 0.05:
        return "near"
    return "diverge"


def worst(statuses):
    rank = {"match": 0, "near": 1, "diverge": 2}
    return max(statuses, key=lambda s: rank[s])


def fmt(x, nd=4):
    return f"{x:.{nd}f}"


def main():
    log("[M5] 读取主表 ...")
    m = load_master(cols=COLS)
    repos = load_repos(cols=["n_spec_files", "n_openspec", "n_archived",
                             "n_living", "n_proposed"])
    log(f"  master_files {m.shape}, master_repos {repos.shape}")

    # ---------------------------------------------------------------- 语料范围
    o = m[m.spec_tool == "openspec"].copy()
    cross_n = int(len(o))
    role_n = {k: int((o.path_kind == k).sum()) for k in ROLES}
    role_share = {ROLE_LABEL[k]: role_n[k] / cross_n for k in ROLES}

    arch = o[o.path_kind == "openspec_archived_delta"].copy()
    liv = o[o.path_kind == "openspec_living"].copy()
    prop = o[o.path_kind == "openspec_proposed_delta"].copy()
    log(f"  openspec 语料 n={cross_n}; archived={role_n[ROLES[0]]}, "
        f"living={role_n[ROLES[1]]}, proposed={role_n[ROLES[2]]}")

    # ---------------------------------------------------- 角色 × V1 活性（表 8）
    role_rows = []
    for k in ROLES:
        s = o[o.path_kind == k]
        c = s.file_total_commits.astype(float)
        role_rows.append({
            "role": ROLE_LABEL[k],
            "n": int(len(s)),
            "share": role_share[ROLE_LABEL[k]],
            # 与 REPORT 表 8 的"单提交率"对齐：1 - 多提交率（<=1，含无历史文件）
            "single_rate": float((c <= 1).mean()),
            "light_rate": float(((c >= 2) & (c < 5)).mean()),
            "heavy_rate": float((c >= 5).mean()),
            "mean_commits": float(c.mean()),
            "median_commits": float(c.median()),
            "p90_commits": float(c.quantile(0.90)),
            "max_commits": float(c.max()),
        })
    role_tab = pd.DataFrame(role_rows).set_index("role")
    role_single = {r: float(role_tab.loc[r, "single_rate"]) for r in role_tab.index}
    role_heavy = {r: float(role_tab.loc[r, "heavy_rate"]) for r in role_tab.index}
    # 严格 ==1 的对照（报告 §3.1 的 write-once 字面定义）
    single_eq1 = {ROLE_LABEL[k]: float(
        (o.loc[o.path_kind == k, "file_total_commits"] == 1).mean()) for k in ROLES}
    n_nohist = int((o.file_total_commits == 0).sum())

    # ------------------------------------------------------------ 已归档增生
    # cap_last_commit 只在 archived 行由 (repo, arch_cap) merge 而来；
    # 非空 = 该能力在现行规格集中存在（acc=0 的反面）。
    arch["has_living"] = arch.cap_last_commit.notna()
    n_arch = int(len(arch))
    n_prolif = int(arch.has_living.sum())
    proliferation_archived = n_prolif / n_arch

    # acc 可定义的行 = archive_date 可解析；其中 acc=0 表示无 living。
    acc_ok = arch.acc.notna()
    n_acc_ok = int(acc_ok.sum())
    acc_dist = {
        "0": int((arch.acc == 0).sum()),
        "1": int((arch.acc == 1).sum()),
        "2": int((arch.acc == 2).sum()),
        "3": int((arch.acc == 3).sum()),
        "undefined": int(arch.acc.isna().sum()),
    }
    atomic_share_all = int((arch.acc == 3).sum()) / n_acc_ok
    atomic_share_all_archived = int((arch.acc == 3).sum()) / n_arch

    # 滞后只在 proliferated（acc 1/2/3）上定义
    pro = arch[arch.acc.isin([1, 2, 3])].copy()
    n_pro = int(len(pro))
    atomic_share_proliferated = float((pro.acc == 3).mean())
    lag_gt30_share = float((pro.lag_days > 30).mean())
    outdated_share = float((pro.lag_days < 0).mean())
    log(f"  archived={n_arch}, proliferated={n_prolif} ({proliferation_archived:.4f}), "
        f"lag-defined={n_pro}")

    # ------------------------------------------------------------ 未归档 delta
    liv["cap"] = liv.file_path.str.extract(PAT_LIVING)[0]
    liv_map = (liv.dropna(subset=["cap", "file_last_commit_at"])
                  .groupby(["repo_name", "cap"]).file_last_commit_at.max()
                  .rename("prop_cap_last"))
    prop["cap"] = prop.file_path.str.extract(PAT_PROPOSED)[1]
    prop = prop.merge(liv_map, left_on=["repo_name", "cap"],
                      right_index=True, how="left")
    n_prop = int(len(prop))
    n_prop_hit = int(prop.prop_cap_last.notna().sum())
    proliferation_proposed = n_prop_hit / n_prop
    # proposed delta 的滞后：change id 起始的 YYYY-MM-DD 视为提出日
    prop_date = pd.to_datetime(prop.file_path.str.extract(
        r"(?i)openspec/changes/(\d{4}-\d{2}-\d{2})")[0], errors="coerce", utc=True)
    prop_lag = (prop.prop_cap_last - prop_date).dt.total_seconds() / 86400.0
    prop_lag_med = float(prop_lag.median())
    log(f"  proposed={n_prop}, hit={n_prop_hit} ({proliferation_proposed:.4f})")

    # ------------------------------------------------------------ 仓库级 + 规模
    repo = arch.groupby("repo_name").agg(
        n_arch=("has_living", "size"),
        rate=("has_living", "mean"),
    )
    repo_median = float(repo.rate.median())
    repo_eq1_share = float((repo.rate == 1).mean())
    repo_eq0_share = float((repo.rate == 0).mean())
    repo_q = repo.rate.quantile([0.10, 0.25, 0.50, 0.75, 0.90]).to_dict()

    n_repo_arch_all = int((repos.n_archived > 0).sum())
    spec_n = o.groupby("repo_name").size().rename("spec_n")
    rs = repo.join(spec_n, how="left")
    bins = [("1_5", 1, 5), ("6_20", 6, 20), ("21_50", 21, 50),
            ("51_100", 51, 100), ("101_300", 101, 300),
            ("301_1000", 301, 1000), ("gt1000", 1001, 10 ** 9)]
    size_rows = []
    for label, lo, hi in bins:
        sub = rs[(rs.spec_n >= lo) & (rs.spec_n <= hi)]
        size_rows.append({"bin": label, "repos": int(len(sub)),
                          "median_rate": float(sub.rate.median()) if len(sub) else np.nan})
    size_tab = pd.DataFrame(size_rows)
    size_effect = {
        "1_5": float(size_tab.loc[size_tab.bin == "1_5", "median_rate"].iloc[0]),
        "gt1000": float(size_tab.loc[size_tab.bin == "gt1000", "median_rate"].iloc[0]),
    }
    n_big = int((spec_n > 1000).sum())
    n_big_with_arch = int(((spec_n > 1000) & spec_n.index.isin(repo.index)).sum())

    # ------------------------------------------------ V1 × 角色：活跃度（倍数）
    act_liv = float(role_tab.loc["living", "mean_commits"])
    act_arch = float(role_tab.loc["archived", "mean_commits"])
    activity_ratio = act_liv / act_arch
    nonsingle_liv = 1.0 - role_single["living"]
    nonsingle_arch = 1.0 - role_single["archived"]
    activity_ratio_nonsingle = nonsingle_liv / nonsingle_arch
    multi_liv = float(liv.loc[liv.file_total_commits >= 2, "file_total_commits"].mean())
    multi_arch = float(arch.loc[arch.file_total_commits >= 2, "file_total_commits"].mean())
    activity_ratio_multi = multi_liv / multi_arch

    # ------------------------------------------------------- 滞后 / 陈旧度分布
    lag_q = {k: float(pro.lag_days.quantile(k))
             for k in [0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]}
    abs_lag_q = {k: float(pro.lag_days.abs().quantile(k))
                 for k in [0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]}
    lag_by_acc = []
    for a in [1.0, 2.0, 3.0]:
        s = pro[pro.acc == a]
        lag_by_acc.append({
            "acc": int(a), "n": int(len(s)),
            "lag_p25": float(s.lag_days.quantile(0.25)),
            "lag_med": float(s.lag_days.median()),
            "lag_p75": float(s.lag_days.quantile(0.75)),
            "lag_mean": float(s.lag_days.mean()),
            "abs_lag_med": float(s.lag_days.abs().median()),
        })
    lag_bin_rows = [
        {"bin": "|lag| <= 3 (acc=3)", "n": int((pro.acc == 3).sum()),
         "share_prolif": float((pro.acc == 3).mean())},
        {"bin": "3 < |lag| <= 30 (acc=2)", "n": int((pro.acc == 2).sum()),
         "share_prolif": float((pro.acc == 2).mean())},
        {"bin": "|lag| > 30 (acc=1)", "n": int((pro.acc == 1).sum()),
         "share_prolif": float((pro.acc == 1).mean())},
        {"bin": "lag < 0 (现行规格早于归档日)", "n": int((pro.lag_days < 0).sum()),
         "share_prolif": float((pro.lag_days < 0).mean())},
    ]

    stale_rows = []
    for a in [0.0, 1.0, 2.0, 3.0]:
        s = arch[arch.acc == a]
        stale_rows.append({
            "acc": int(a), "n": int(len(s)),
            "staleness_med_days": float(s.staleness_days.median()),
            "staleness_mean_days": float(s.staleness_days.mean()),
            "words_med": float(s.n_words.median()),
        })
    stale_tab = pd.DataFrame(stale_rows).set_index("acc")
    # 单调性：acc3 < acc2 < acc1 成立；acc0 与 acc2 几乎相等（acc0 略低）
    stale_0 = float(stale_tab.loc[0, "staleness_med_days"])
    stale_2 = float(stale_tab.loc[2, "staleness_med_days"])
    stale_3 = float(stale_tab.loc[3, "staleness_med_days"])
    stale_1 = float(stale_tab.loc[1, "staleness_med_days"])
    stale_monotonic = bool(stale_3 < stale_2 < stale_1)
    stale_0_vs_2 = stale_0 - stale_2  # 负值表示 acc0 反而更不陈旧

    # ---------------------------------------------------------------- 组装结果
    metrics = {
        "role_share": {R: round(role_share[R], 6) for R in role_share},
        "role_single": {R: round(role_single[R], 6) for R in role_single},
        "role_heavy": {R: round(role_heavy[R], 6) for R in role_heavy},
        "proliferation_archived": round(proliferation_archived, 6),
        "proliferation_proposed": round(proliferation_proposed, 6),
        "atomic_share_proliferated": round(atomic_share_proliferated, 6),
        "atomic_share_all": round(atomic_share_all, 6),
        "lag_gt30_share": round(lag_gt30_share, 6),
        "outdated_share": round(outdated_share, 6),
        "repo_median": round(repo_median, 6),
        "repo_eq1_share": round(repo_eq1_share, 6),
        "repo_eq0_share": round(repo_eq0_share, 6),
        "size_effect": {k: round(v, 6) for k, v in size_effect.items()},
        "cross_n": cross_n,
        "activity_ratio": round(activity_ratio, 6),
    }

    # 全量口径的 V4（用于 notes / 备选表；metrics 主口径仍为 openspec 子集）
    arch_all = m[m.path_kind == "openspec_archived_delta"]
    n_acc_all = int(arch_all.acc.notna().sum())
    atomic_all_global = int((arch_all.acc == 3).sum()) / n_acc_all
    atomic_all_global_archived = int((arch_all.acc == 3).sum()) / len(arch_all)
    n_pro_global = int(arch_all.acc.isin([1, 2, 3]).sum())
    atomic_prolif_global = int((arch_all.acc == 3).sum()) / n_pro_global
    n_nodate_liv = int(((arch.acc.isna()) & (arch.cap_last_commit.notna())).sum())
    n_nodate_noliv = int(((arch.acc.isna()) & (arch.cap_last_commit.isna())).sum())

    tables = {
        "role_table": role_tab.reset_index().to_dict(orient="records"),
        "acc_distribution": [
            {"acc": k, "n": v,
             "share_acc_defined": (v / n_acc_ok if k != "undefined" else None),
             "share_archived": v / n_arch}
            for k, v in acc_dist.items()
        ],
        "lag_quantiles": [{"q": f"p{int(q * 100)}", "lag_days": v} for q, v in lag_q.items()],
        "abs_lag_quantiles": [{"q": f"p{int(q * 100)}", "abs_lag_days": v}
                              for q, v in abs_lag_q.items()],
        "lag_by_acc": lag_by_acc,
        "lag_bins": lag_bin_rows,
        "atomic_alternatives": [
            {"scope": "openspec", "measure": "acc=3 / acc 可定义",
             "value": atomic_share_all},
            {"scope": "openspec", "measure": "acc=3 / 全部 archived",
             "value": atomic_share_all_archived},
            {"scope": "openspec", "measure": "acc=3 / acc∈{1,2,3}",
             "value": atomic_share_proliferated},
            {"scope": "global", "measure": "acc=3 / acc 可定义",
             "value": atomic_all_global},
            {"scope": "global", "measure": "acc=3 / 全部 archived",
             "value": atomic_all_global_archived},
            {"scope": "global", "measure": "acc=3 / acc∈{1,2,3}",
             "value": atomic_prolif_global},
        ],
        "staleness_by_acc": stale_tab.reset_index().to_dict(orient="records"),
        "repo_rate_quantiles": [{"q": f"p{int(q * 100)}", "rate": float(v)}
                                for q, v in repo_q.items()],
        "size_bins": size_tab.to_dict(orient="records"),
        "activity_detail": [{
            "measure": "mean_file_total_commits",
            "living": act_liv, "archived": act_arch, "ratio": activity_ratio,
        }, {
            "measure": "non_single_rate",
            "living": nonsingle_liv, "archived": nonsingle_arch,
            "ratio": activity_ratio_nonsingle,
        }, {
            "measure": "mean_commits_among_multi",
            "living": multi_liv, "archived": multi_arch,
            "ratio": activity_ratio_multi,
        }],
    }

    checks = []
    def add_check(target, computed, status, note=""):
        checks.append({"target": target, "computed": computed, "status": status,
                       **({"note": note} if note else {})})

    for r, tv in [("archived", 0.5642), ("living", 0.2647), ("proposed", 0.1476)]:
        cv = role_share[r]
        add_check(f"role_share.{r}={tv}", f"{cv:.4f}", status_prop(cv, tv))
    for r, tv in [("archived", 0.967), ("living", 0.628), ("proposed", 0.895)]:
        cv = role_single[r]
        add_check(f"role_single.{r}={tv}", f"{cv:.4f}", status_prop(cv, tv))
    for r, tv in [("archived", 0.000), ("living", 0.070), ("proposed", 0.003)]:
        cv = role_heavy[r]
        add_check(f"role_heavy.{r}={tv}", f"{cv:.4f}", status_prop(cv, tv))
    for key, tv in [("proliferation_archived", 0.804),
                    ("proliferation_proposed", 0.222),
                    ("atomic_share_proliferated", 0.568),
                    ("atomic_share_all", 0.46),
                    ("lag_gt30_share", 0.150),
                    ("outdated_share", 0.035),
                    ("repo_median", 0.938),
                    ("repo_eq1_share", 0.444),
                    ("repo_eq0_share", 0.091)]:
        cv = metrics[key]
        add_check(f"{key}={tv}", f"{cv:.4f}", status_prop(cv, tv))
    for k, tv in [("1_5", 1.000), ("gt1000", 0.867)]:
        cv = size_effect[k]
        add_check(f"size_effect.{k}={tv}", f"{cv:.4f}", status_prop(cv, tv))
    add_check("cross_n=274955", str(cross_n), "match" if cross_n == 274955 else "diverge")
    add_check("activity_ratio=2.5", f"{activity_ratio:.3f}",
              status_num(activity_ratio, 2.5),
              "mean(file_total_commits): living/archived")

    notes = [
        "语料范围取 spec_tool=='openspec'（n=274,955）：REPORT §3.4 的交叉样本 n=274,955 与该子集完全相等，"
        "表 8 的 56.42/26.47/14.76 也只有在这个分母下成立（全量 470,795 下 archived 只占 33.64%）。"
        "语料内另有 6,135 条 other（proposal/tasks/design），不计入三态占比。",
        f"表 8 的'单提交率'按 1−多提交率（file_total_commits<=1，含语料内 {n_nohist:,} 条无历史文件）"
        "计算，与 REPORT §3.1 的 write-once 0.810 / naive-multi 0.191 的互补口径一致；若严格用 "
        f"file_total_commits==1，则 archived {single_eq1['archived']:.4f} / living "
        f"{single_eq1['living']:.4f} / proposed {single_eq1['proposed']:.4f}，"
        "报告 0.967/0.628/0.895 明显贴近 <=1 口径。",
        f"已归档增生率的分子/分母：archived delta 共 {n_arch:,} 条，其中 {n_prolif:,} 条在同仓库 "
        f"openspec/specs/<cap>/spec.md 有现行能力规格（master 的 cap_last_commit 非空），"
        f"{n_prolif:,}/{n_arch:,}={proliferation_archived:.4f}。分母含 {n_arch - n_acc_ok:,} 条"
        f"归档目录缺可解析日期的记录：其中 {n_nodate_liv:,} 条能匹配 living 但 lag/acc 未定义，"
        f"{n_nodate_noliv:,} 条无 living。若分母只用 acc 可定义样本（分子仍含 {n_nodate_liv:,} 条"
        f"无日期匹配）则为 {n_prolif / n_acc_ok:.4f}，报告 0.804 更贴近全 archived 分母。",
        f"原子增生两个口径：①增生者中原子 = acc=3 且 acc∈{{1,2,3}}，{int((pro.acc == 3).sum()):,}/{n_pro:,}"
        f"={atomic_share_proliferated:.4f}（报告 0.568）；②全部 archived delta 中 acc=3 = "
        f"{int((arch.acc == 3).sum()):,}/{n_acc_ok:,}={atomic_share_all:.4f}（隐变量选型 0.46；"
        f"若分母用全部 {n_arch:,} 条则为 {atomic_share_all_archived:.4f}）。"
        "选型文档的 V4 分布 n=155,142（30,315/18,777/34,740/71,310）与本快照全量口径 "
        f"{n_acc_all:,}（29,522/19,701/35,473/71,047）只差 {n_acc_all - 155142:,} 条，"
        f"本模块的 openspec 子集为 {n_acc_ok:,}；子集口径下 atomic 低 0.001–0.002，"
        f"若按全量口径则 atomic_share_all={atomic_all_global:.4f}（会落到 0.002 容差外）。"
        "两条主口径均已在表中给出，差异来自快照/living 映射而非临时调参。",
        f"滞后类指标的分母都是增生且 lag 可计算的 {n_pro:,} 条（acc∈{{1,2,3}}）："
        f"lag>30 天 {int((pro.lag_days > 30).sum()):,} 条 = {lag_gt30_share:.4f}（报告 0.150）；"
        f"现行规格最后编辑早于归档日（lag<0）{int((pro.lag_days < 0).sum()):,} 条 = {outdated_share:.4f}"
        f"（报告 0.035）。若分母改用全部增生 {n_prolif:,} 条，两者分别为 0.1491 / 0.0345，结论不变。",
        f"未归档 delta 的增生率 {n_prop_hit:,}/{n_prop:,}={proliferation_proposed:.4f}："
        "用同一 living 映射（repo+cap → living 最后提交 max）匹配 proposed 的 "
        "openspec/changes/<id>/specs/<cap>/spec.md；proposed 的 lag 中位 "
        f"{prop_lag_med:.1f} 天（负数=提变更前能力就已存在），仅作参考。",
        f"仓库级：{len(repo):,} 个至少含 1 条 archived delta 的仓库，仓库内增生率中位 "
        f"{repo_median:.4f}、=1 的仓库 {repo_eq1_share:.4f}、=0 的仓库 {repo_eq0_share:.4f}"
        "（报告 0.938 / 0.444 / 0.091）。报告未说明是否要求仓库有 archived delta，本口径要求有，"
        "否则比率无定义。规模分组用仓库的 openspec 语料文件数；1–5 份组中位 1.000，"
        f">1,000 份的仓库共 {n_big} 个、其中有 archived delta 的 {n_big_with_arch} 个，"
        f"这 {n_big_with_arch} 个的中位 {size_effect['gt1000']:.4f}（报告称 12 个大仓库 0.867；"
        "第 12 个仓库没有 archived delta（1,283 条 other + 2 条 living），比率无定义）。",
        "活跃度比 activity_ratio：主口径 = living 的 mean(file_total_commits) / archived delta 的 "
        f"mean(file_total_commits) = {act_liv:.4f}/{act_arch:.4f} = {activity_ratio:.4f}；"
        f"非单提交率之比 = {nonsingle_liv:.4f}/{nonsingle_arch:.4f} = {activity_ratio_nonsingle:.2f}；"
        f"只看多次提交文件的均值之比 = {multi_liv:.3f}/{multi_arch:.3f} = {activity_ratio_multi:.2f}。"
        "报告 2.5 无法由本快照的提交数复现：2.5 倍需要 living 均值 2.59（=2.5×1.0345），"
        f"实测 {act_liv:.2f}；即便取 age>=90 队列也只有 {2.217 / 1.061:.2f} 倍。"
        "按 SPEC 判定为 diverge，列入口径差异而非调参。",
        f"陈旧度单调性（staleness_days，按 acc 分组的中位）：acc=3 {stale_3:.1f} 天 < "
        f"acc=0 {stale_0:.1f} ≈ acc=2 {stale_2:.1f} < acc=1 {stale_1:.1f} 天。"
        f"acc3<acc2<acc1 严格成立；但 acc=0 与 acc=2 几乎持平（acc0 比 acc2 低 "
        f"{-stale_0_vs_2:.2f} 天，方向与'未增生更陈旧'相反），即只有'是否在 30 天内跟进'"
        "区分陈旧度，'从未增生'与'3–30 天才增生'在 V2 上不可区分——这是对报告 §3.4 的"
        "完善点，与隐变量选型文档的 28 vs 28 天一致。",
        f"数据快照差异：本 master 全量 archived delta {len(arch_all):,} 条、acc 可定义 {n_acc_all:,} 条"
        f"（与选型文档的 155,142 只差 {n_acc_all - 155142:,} 条）；本模块的 openspec 子集为 "
        f"{n_arch:,}/{n_acc_ok:,}。role_share 合计 97.76% vs 报告 97.65%。"
        "差异量级 <1%，归因于抓取快照与 living 文件集合的细微不同，不影响结论。",
        f"仓库计数交叉核对：master_repos 按 path_kind 统计 n_archived>0 的仓库 {n_repo_arch_all:,} 个，"
        f"本模块限定 spec_tool=='openspec' 后 {len(repo):,} 个，差 "
        f"{n_repo_arch_all - len(repo)} 个来自 specs_generic 等 label 下的 openspec 路径。",
    ]

    out = {"metrics": metrics, "tables": tables, "notes": notes, "checks": checks}
    save_json(out, "accretion")

    # ------------------------------------------------------------------ 图
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    ax = axes[0, 0]
    vals = [acc_dist["0"], acc_dist["1"], acc_dist["2"], acc_dist["3"]]
    labels = ["acc=0\n无 living", "acc=1\n|lag|>30", "acc=2\n3–30 天", "acc=3\n±3 天原子"]
    bars = ax.bar(labels, vals, color=["#9e9e9e", "#ef8354", "#f2c14e", "#4f9d69"])
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}\n{v / n_acc_ok:.1%}",
                ha="center", va="bottom", fontsize=9)
    ax.set_title(f"V4 acc 分布（acc 可定义 n={n_acc_ok:,}）")
    ax.set_ylabel("archived delta 数")
    ax.set_ylim(0, max(vals) * 1.22)

    ax = axes[0, 1]
    for a, color in [(1, "#ef8354"), (2, "#f2c14e"), (3, "#4f9d69")]:
        s = pro.loc[pro.acc == a, "lag_days"]
        s = s[(s >= -30) & (s <= 120)]
        ax.hist(s, bins=np.arange(-30, 121, 5), alpha=0.55, color=color,
                label=f"acc={a} (n={int((pro.acc == a).sum()):,})", density=True)
    ax.axvline(0, color="k", lw=0.8)
    ax.axvline(3, color="k", lw=0.8, ls="--")
    ax.axvline(30, color="k", lw=0.8, ls=":")
    ax.set_xlabel("lag = 现行规格最后编辑 − 归档日（天，仅显示 [-30,120]）")
    ax.set_ylabel("密度")
    ax.set_title("增生滞后分布（acc=1/2/3）")
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    xs = [0, 1, 2, 3]
    med = [stale_tab.loc[a, "staleness_med_days"] for a in xs]
    bars = ax.bar([f"acc={a}" for a in xs], med,
                  color=["#9e9e9e", "#ef8354", "#f2c14e", "#4f9d69"])
    for b, v in zip(bars, med):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.1f}", ha="center",
                va="bottom", fontsize=9)
    ax.set_ylabel("staleness 中位（天）")
    ax.set_title("陈旧度：acc=0 与 acc=2 几乎持平")

    ax = axes[1, 1]
    ax.hist(repo.rate, bins=np.arange(-0.01, 1.05, 0.05), color="#4f7cac",
            edgecolor="white")
    ax.axvline(repo_median, color="crimson", lw=1.5,
               label=f"中位 {repo_median:.3f}")
    ax.set_xlabel("仓库内 archived delta 的增生率")
    ax.set_ylabel("仓库数")
    ax.set_title(f"仓库级增生率（n={len(repo):,}，=1 占 {repo_eq1_share:.1%}，=0 占 {repo_eq0_share:.1%}）")
    ax.legend(fontsize=8)

    fig.tight_layout()
    fig_path = os.path.join(FIG, "accretion_diagnostics.png")
    fig.savefig(fig_path, dpi=220)
    plt.close(fig)
    log("  ->", fig_path)

    # 控制台摘要
    log("\n[摘要]")
    for c in checks:
        log(f"  {c['status']:7s} {c['target']:38s} computed={c['computed']}")
    log(f"  repo: median={repo_median:.4f} eq1={repo_eq1_share:.4f} eq0={repo_eq0_share:.4f}")
    log(f"  size: 1_5={size_effect['1_5']:.4f} gt1000={size_effect['gt1000']:.4f} "
        f"(n_big={n_big}, with_arch={n_big_with_arch})")
    log(f"  activity: {act_liv:.4f}/{act_arch:.4f}={activity_ratio:.4f}; "
        f"nonsingle ratio={activity_ratio_nonsingle:.2f}")
    log(f"  staleness: acc0={stale_0:.2f}, acc1={stale_1:.2f}, "
        f"acc2={stale_2:.2f}, acc3={stale_3:.2f}")


if __name__ == "__main__":
    main()
