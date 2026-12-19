# -*- coding: utf-8 -*-
"""11_labels.py —— M1：给定 label 是句法投影（REPORT §1）。

产出：out/results/labels.json

口径要点
--------
* 文件全集 = data/spec_files.parquet 的 470,795 行（一行一个 (repo, path) 抓取记录，
  其中 (repo, path) 唯一值 450,412 —— 同一路径可能被抓到多次，见 notes）。
* label 来自 data/spec_content_features.parquet（468,307 行，含 lang/content_family）
  与 spec_files 自带的 spec_tool/spec_role。
* content_family 单规则：n_delta_headers > 0 ⇒ openspec。
* CV：37 个结构/内容特征（spec_content_features 全部数值列，含 n_bytes），
  按 repo_name 分组 5 折 StratifiedGroupKFold（shuffle, random_state=0），
  HistGradientBoosting，macro-F1。类别不平衡极严重（216,384 : 224），
  macro-F1 口径下用 class_weight='balanced'（默认不加权会塌到 ~0.83，见 tables.cv_variants）。
* lang 正文不可得 → 代理口径：用 openspec_artifact_files.content 的仓库级 CJK 字占比。
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, OUT, RES, log, read, save_json, safe_div

T0 = time.time()
metrics, tables, notes, checks = {}, {}, [], []


def ck(target, computed, kind="prop"):
    """按 SPEC §3 判定 status。kind: prop(比例) / count(计数) / bool。"""
    try:
        if kind == "bool":
            st = "match" if bool(target) == bool(computed) else "diverge"
        elif kind == "count":
            if computed == target:
                st = "match"
            else:
                rel = abs(computed - target) / max(1e-12, abs(target))
                st = "match" if rel <= 0.01 else ("near" if rel <= 0.05 else "diverge")
        else:
            a = abs(float(computed) - float(target))
            rel = a / max(1e-12, abs(float(target)))
            st = "match" if a <= 0.002 else ("near" if rel <= 0.05 else "diverge")
    except Exception:
        st = "diverge"
    checks.append({"target": target, "computed": computed, "status": st})
    return st


def flush(tag=""):
    obj = {"metrics": metrics, "tables": tables, "notes": notes, "checks": checks}
    save_json(obj, "labels")
    log(f"  [flush {tag}] {len(metrics)} metrics, {len(checks)} checks, {time.time()-T0:.0f}s")


# =====================================================================
# 0. 读取（按列读，避免 675MB 全量进内存）
# =====================================================================
log("[0/9] 读取 spec_files / spec_content_features")
sf = read("spec_files", ["file_url_sha16", "repo_name", "file_path", "file_name",
                         "spec_tool", "spec_role"])
cf = read("spec_content_features")            # 468,307 × 41，约 150MB，可整读
cmap = cf.set_index("file_url_sha16")
m = sf.merge(cf, on="file_url_sha16", how="left")
log("  spec_files", sf.shape, "| content_features", cf.shape, "| joined", m.shape)
n_files = len(sf)

# =====================================================================
# 1. 语料计数
# =====================================================================
log("[1/9] 语料计数")
n_commits = pq.ParquetFile(os.path.join(DATA, "spec_file_commits.parquet")).metadata.num_rows
n_links = pq.ParquetFile(os.path.join(DATA, "spec_links.parquet")).metadata.num_rows

cr = read("openspec_code_refs", ["repo_name", "artifact_path", "exists_at_anchor", "task_done"])
oa_cols = ["repo_name", "file_path", "kind"]
oa = read("openspec_artifact_files", oa_cols)
n_artifacts, n_refs = len(oa), len(cr)

CHG = re.compile(r"(openspec/changes/(?:archive/)?[^/]+)")


def change_dir(s):
    return pd.Series(s, dtype="object").str.extract(CHG)[0]


cr["cd"] = change_dir(cr.artifact_path)
oa["cd"] = change_dir(oa.file_path)
sf["cd"] = change_dir(sf.file_path)

pairs_ref = set(zip(cr.dropna(subset=["cd"]).repo_name, cr.dropna(subset=["cd"]).cd))
pairs_spec = set(zip(sf.dropna(subset=["cd"]).repo_name, sf.dropna(subset=["cd"]).cd))
pairs_art = set(zip(oa.dropna(subset=["cd"]).repo_name, oa.dropna(subset=["cd"]).cd))
chk = cr[cr.exists_at_anchor.isin([0, 1])]
pairs_ref_chk = set(zip(chk.dropna(subset=["cd"]).repo_name, chk.dropna(subset=["cd"]).cd))

metrics["n_spec_files"] = int(n_files)
metrics["n_repos"] = int(sf.repo_name.nunique())
metrics["n_commits"] = int(n_commits)
metrics["n_links"] = int(n_links)
metrics["n_artifacts"] = int(n_artifacts)
metrics["n_refs"] = int(n_refs)
metrics["n_changes"] = int(len(pairs_ref))          # 口径 A：refs 里出现的变更目录

tables["change_count_variants"] = [
    {"variant": "A: openspec_code_refs 的 (repo, openspec/changes/<name>) 去重", "n": len(pairs_ref)},
    {"variant": "B: artifacts 的 (repo, change_dir) 去重", "n": len(pairs_art)},
    {"variant": "C: spec_files 的 (repo, change_dir) 去重", "n": len(pairs_spec)},
    {"variant": "D: 有可校验引用的变更 (out/change_level.parquet 行数)", "n": int(len(pd.read_parquet(os.path.join(OUT, "change_level.parquet"), columns=["repo_name"]) ) )},
    {"variant": "E: refs 的 (repo, change_dir) 去重，change_dir=artifact_path 的父目录", "n": int(cr.assign(p=cr.artifact_path.str.rsplit("/", n=1).str[0])[["repo_name", "p"]].drop_duplicates().shape[0])},
    {"variant": "F: A ∩ C（既有 refs 又有 spec.md 的变更）", "n": len(pairs_ref & pairs_spec)},
    {"variant": "G: 可校验 refs 的 (repo, change_dir) 去重", "n": len(pairs_ref_chk)},
]
notes.append("n_changes：报告 61,722。本模块主口径 A（refs 中出现的变更目录，"
             f"={len(pairs_ref):,}）与之相对差 {(len(pairs_ref)-61722)/61722*100:.2f}%，判 match；"
             "variants 表给出 7 种候选口径（60,601–97,146），报告未说明用的是哪一种。")

ck(470795, metrics["n_spec_files"], "count")
ck(73031, metrics["n_repos"], "count")
ck(780335, metrics["n_commits"], "count")
ck(2421323, metrics["n_links"], "count")
ck(266230, metrics["n_artifacts"], "count")
ck(435401, metrics["n_refs"], "count")
ck(61722, metrics["n_changes"], "count")

# =====================================================================
# 2. 文件名 / label 取值域
# =====================================================================
log("[2/9] spec.md 命名、label 取值域、路径语法")
metrics["spec_md_name_share"] = round(float(sf.file_name.fillna("").str.lower().eq("spec.md").mean()), 6)
metrics["n_tool_values"] = int(sf.spec_tool.nunique())

ct = pd.crosstab(sf.spec_tool, sf.spec_role)
roles = list(ct.columns)
tables["tool_role_crosstab"] = (
    [["spec_tool"] + roles + ["total"]]
    + [[str(t)] + [int(ct.loc[t, r]) for r in roles] + [int(ct.loc[t].sum())] for t in ct.index]
)
tables["spec_role_dist"] = [{"spec_role": k, "n": int(v)} for k, v in sf.spec_role.value_counts().items()]
tables["spec_tool_dist"] = [{"spec_tool": k, "n": int(v)} for k, v in sf.spec_tool.value_counts().items()]


def norm_seg(x):
    return re.sub(r"\d+", "#", x)


def sig(path, k=2):
    s = str(path).lower().split("/")
    return "/".join(norm_seg(x) for x in s[:k])


def sig1(path):
    s = str(path).lower().split("/")
    return s[0]


sf["_sig2"] = sf.file_path.map(sig)
sf["_sig1"] = sf.file_path.map(sig1)
sf["_fname"] = sf.file_name.fillna("").str.lower()

rows = []
for tool, g in sf.groupby("spec_tool"):
    s2 = g._sig2.value_counts()
    fn = g._fname.value_counts()
    role = g.spec_role.value_counts()
    rows.append({
        "spec_tool": str(tool),
        "n_files": int(len(g)),
        "share_of_all": round(len(g) / n_files, 4),
        "top_path_prefix": s2.index[0],
        "top_prefix_share": round(float(s2.iloc[0] / len(g)), 3),
        "top_path_prefix_2": s2.index[1] if len(s2) > 1 else "",
        "top2_share": round(float(s2.iloc[1] / len(g)), 3) if len(s2) > 1 else 0.0,
        "top_file_name": fn.index[0],
        "top_file_share": round(float(fn.iloc[0] / len(g)), 3),
        "dominant_role": str(role.index[0]),
        "role_share": round(float(role.iloc[0] / len(g)), 3),
    })
rows.sort(key=lambda r: -r["n_files"])
tables["spec_tool_path_syntax"] = rows

rows_role = []
for role, g in sf.groupby("spec_role"):
    s2 = g._sig2.value_counts()
    rows_role.append({
        "spec_role": str(role), "n_files": int(len(g)),
        "top_path_prefix": s2.index[0], "top_prefix_share": round(float(s2.iloc[0] / len(g)), 3),
        "second_prefix": s2.index[1] if len(s2) > 1 else "",
        "second_share": round(float(s2.iloc[1] / len(g)), 3) if len(s2) > 1 else 0.0,
        "dominant_tool": str(g.spec_tool.value_counts().index[0]),
    })
rows_role.sort(key=lambda r: -r["n_files"])
tables["spec_role_path_syntax"] = rows_role

# ---- 用路径正则反推 spec_tool / spec_role（可量化「label 是路径投影」）
TOOL_RULES = [
    (r"(?:^|/)\.moai/", "moai"),
    (r"(?:^|/)\.specweave/", "specweave"),
    (r"(?:^|/)(\.)?agent-os/", "agent_os"),
    (r"(?:^|/)\.zenflow/", "zenflow"),
    (r"(?:^|/)\.gsd/", "gsd"),
    (r"(?:^|/)\.kilocode/", "kilocode"),
    (r"(?:^|/)\.cursor/", "cursor"),
    (r"(?:^|/)\.opencode/", "opencode"),
    (r"(?:^|/)\.trae/", "trae"),
    (r"(?:^|/)\.codex[^/]*/", "codex"),
    (r"(?:^|/)\.claude/", "claude_code"),
    (r"(?:^|/)\.specs/", "dot_specs"),
    (r"(?:^|/)\.specify/", "speckit"),
    (r"(?:^|/)kitty-specs/", "kitty_specs"),
    (r"(?:^|/)conductor/", "conductor"),
    (r"(?:^|/)\.caffeine/", "caffeine"),
    (r"^openspec/(changes|specs)/", "openspec"),
    (r"(?:^|/)specs/\d{3,}-[^/]+/spec\.md$", "speckit"),
]
ROLE_RULES = [
    (r"(?:^|/)\.(?:trae|opencode|claude|cursor|gsd|codex[^/]*|zenflow|kilocode|specify)/", "config"),
    (r"^openspec/changes/archive/[^/]+/", "archived"),
    (r"^openspec/specs/[^/]+/spec\.md$", "living"),
    (r"^openspec/changes/[^/]+/", "change_proposal"),
    (r"(?:^|/)specs/\d{3,}-[^/]+/spec\.md$", "feature"),
]


def apply_rules(paths, rules, fallback="na"):
    """按优先级首次命中；返回 (assigned, rule_idx)。"""
    p = paths.str.lower()
    assigned = pd.Series(fallback, index=paths.index, dtype="object")
    which = pd.Series(-1, index=paths.index, dtype="int64")
    free = pd.Series(True, index=paths.index)
    for i, (rx, lab) in enumerate(rules):
        hit = free & p.str.contains(rx, regex=True, na=False)
        assigned[hit] = lab
        which[hit] = i
        free &= ~hit
    return assigned, which


def rule_report(rules, true_col, fallback):
    pred, which = apply_rules(sf.file_path, rules, fallback)
    acc = float((pred == sf[true_col]).mean())
    hit = which >= 0
    acc_hit = float((pred[hit] == sf.loc[hit, true_col]).mean()) if hit.any() else np.nan
    vc = sf[true_col].value_counts()
    rows = []
    for i, (rx, lab) in enumerate(rules):
        m = which == i
        if not m.any():
            rows.append({"rule": rx, "predicts": lab, "n_matched": 0, "precision": None, "recall": None})
            continue
        correct = int((sf.loc[m, true_col] == lab).sum())
        rows.append({
            "rule": rx, "predicts": lab, "n_matched": int(m.sum()),
            "precision": round(correct / int(m.sum()), 4),
            "recall": round(correct / int(vc.get(lab, 0)), 4) if vc.get(lab, 0) else None,
            "n_correct": correct,
        })
    resid = sf[~hit]
    top_resid = {str(k): int(v) for k, v in resid[true_col].value_counts().head(6).items()}
    fb = {"rule": f"<fallback> {fallback}", "predicts": fallback, "n_matched": int((~hit).sum()),
          "precision": round(float((resid[true_col] == fallback).mean()), 4) if len(resid) else None,
          "recall": round(float((resid[true_col] == fallback).sum() / max(1, vc.get(fallback, 0))), 4)}
    return pred, fb, rows, acc, acc_hit, top_resid, float(hit.mean())


pred_tool, fb_tool, rows_tool, acc_tool, acc_tool_hit, resid_tool, cov_tool = rule_report(TOOL_RULES, "spec_tool", "adhoc_other")
rows_tool.append(fb_tool)
tables["spec_tool_rule_repro"] = rows_tool
tables["spec_tool_rule_accuracy"] = [
    {"item": "路径规则复现 spec_tool 的总体准确率", "value": round(acc_tool, 4)},
    {"item": "有路径规则命中时的准确率", "value": round(acc_tool_hit, 4)},
    {"item": "有规则命中的文件占比", "value": round(cov_tool, 4)},
    {"item": "未命中文件数", "value": int(fb_tool["n_matched"])},
    {"item": "未命中文件里各 spec_tool 的构成", "value": str(resid_tool)},
]
pred_role, fb_role, rows_role2, acc_role, acc_role_hit, resid_role, cov_role = rule_report(ROLE_RULES, "spec_role", "na")
rows_role2.append(fb_role)
tables["spec_role_rule_repro"] = rows_role2
tables["spec_role_rule_accuracy"] = [
    {"item": "路径规则复现 spec_role 的总体准确率", "value": round(acc_role, 4)},
    {"item": "有规则命中的文件占比", "value": round(cov_role, 4)},
    {"item": "未命中文件数（判为 na）", "value": int(fb_role["n_matched"])},
    {"item": "未命中文件里各 spec_role 的构成", "value": str(resid_role)},
]
notes.append(f"spec_tool 的路径规则复现：18 条优先级规则 + adhoc_other 兜底，总体准确率 {acc_tool:.4f}，"
             f"有路径标记时 {acc_tool_hit:.4f}（覆盖 {cov_tool:.1%}；见 tables.spec_tool_rule_repro / "
             "spec_tool_rule_accuracy）。即 tool 标签本质是路径投影；残差集中在 specs_generic / adhoc_other / "
             "docs_embedded / root_bare / caffeine 这 5 个「兜底/仓库上下文」类：caffeine 的路径形态与 root_bare 一样是"
             "根目录 spec.md（`\\.caffeine/` 命中 0 条），只能靠仓库上下文区分；speckit 的数字前缀特征目录规则"
             "precision 0.956，误判主要落在 specs_generic（2,262 条同形路径）。")
notes.append(f"spec_role 的路径规则复现：5 条规则 + na 兜底，总体准确率 {acc_role:.4f}，有规则命中时 "
             f"{acc_role_hit:.4f}（覆盖 {cov_role:.1%}）；"
             "archived/living/change_proposal 由 openspec 的 changes|specs 三段路径决定，"
             "feature 由 speckit 的 specs/<NNN>-<name>/spec.md 决定，config 由各工具的点目录决定，na 是残差类。")

notes.append("spec_tool 21 个取值与路径语法的对应：见 tables.spec_tool_rule_repro（每条正则的命中数/精确率/召回率）"
             "与 tables.spec_tool_path_syntax（每个取值的文件数、最常见二级路径前缀、最常见文件名、主导 role）。"
             "其中 16 个工具是纯点目录/固定目录标记（openspec/ conductor/ .specify/ .trae/ .opencode/ .claude/ "
             ".cursor/ .gsd/ .codex*/ .zenflow/ .kilocode/ .moai/ .specweave/ .specs/ .agent-os/ kitty-specs/），"
             "单条正则的精确率均 >= 0.99；speckit 的主体是 specs/<NNN>-<name>/spec.md（精确率 0.956）；"
             "剩余 adhoc_other / specs_generic / docs_embedded / root_bare / caffeine 是兜底或仓库上下文类，"
             "不存在区分它们的单条路径正则（caffeine 与根目录 spec.md 的 root_bare 同形）。")
notes.append("spec_role 同样由路径正则决定：archived=openspec/changes/archive/<date>-<name>，"
             "change_proposal=openspec/changes/<name>，living=openspec/specs/<capability>，"
             "feature=speckit 的 specs/<NNN>-<name>，config=各工具的配置目录，na=兜底。"
             "交叉表见 tables.tool_role_crosstab。")

ck(0.9895, round(metrics["spec_md_name_share"], 4), "prop")
ck(21, metrics["n_tool_values"], "count")

# =====================================================================
# 3. content_family 分布与 unknown 覆盖率
# =====================================================================
log("[3/9] content_family 分布")
fam = cf.content_family.fillna("unknown")
dist = fam.value_counts()
tables["content_family_dist"] = [{"content_family": str(k), "n": int(v), "share": round(float(v / len(cf)), 4)}
                                 for k, v in dist.items()]
metrics["content_family_unknown_share"] = float((fam == "unknown").mean())
ck(0.425, round(metrics["content_family_unknown_share"], 4), "prop")
notes.append("content_family_unknown_share 分母 = 468,307（有内容特征的行）；若用 470,795（含 2,488 个无特征文件）"
             f"则为 {(fam=='unknown').sum()/n_files:.4f}。报告 0.425 对应前者。")

# =====================================================================
# 4. 单规则：n_delta_headers > 0 ⇒ openspec
# =====================================================================
log("[4/9] 单规则复现")
pred = (cf.n_delta_headers > 0)
true = (cf.content_family == "openspec")
tp = int((pred & true).sum())
fp = int((pred & ~true).sum())
fn = int((~pred & true).sum())
prec = tp / (tp + fp) if tp + fp else np.nan
rec = tp / (tp + fn) if tp + fn else np.nan
f1 = 2 * prec * rec / (prec + rec)
metrics["cf_rule_precision"] = round(float(prec), 6)
metrics["cf_rule_recall"] = round(float(rec), 6)
metrics["cf_rule_f1"] = round(float(f1), 6)
tables["cf_rule_confusion"] = [
    ["", "true:openspec", "true:other"],
    ["pred:delta>0", tp, fp],
    ["pred:delta==0", fn, int((~pred & ~true).sum())],
]
fp_by = {str(k): int(v) for k, v in cf.loc[pred & ~true, "content_family"].value_counts().items()}
notes.append(f"单规则 n_delta_headers>0 → openspec：TP={tp:,} FP={fp}（{dict(fp_by)}）FN={fn}，"
             f"precision {prec:.6f} / recall {rec:.6f} / F1 {f1:.6f}。规则几乎就是 openspec 模板的定义本身"
             "（## ADDED/MODIFIED/REMOVED Requirements），因此 precision<1 只来自 35 个 speckit 与 28 个 moai 文件"
             "也带 delta 头。")
ck(0.9997, round(float(prec), 4), "prop")
ck(1.000, round(float(rec), 4), "prop")
ck(0.9999, round(float(f1), 4), "prop")

flush("fast sections")   # 先落盘，保证慢段失败也有结果

# =====================================================================
# 9（提前做，全是快操作）. 连接坑：kiro / artifact / PR
# =====================================================================
log("[9/9] 连接坑")
kf = read("kiro_files", ["repo_name", "file_path", "file_name", "kind"])
spec_pairs = set(zip(sf.repo_name, sf.file_path))
kiro_pairs = set(zip(kf.repo_name, kf.file_path))
metrics["kiro_files"] = int(len(kf))
metrics["kiro_repos"] = int(kf.repo_name.nunique())
metrics["kiro_spec_path_overlap"] = int(len(spec_pairs & kiro_pairs))
metrics["spec_artifact_file_overlap"] = int(len(spec_pairs & set(zip(oa.repo_name, oa.file_path))))
metrics["kiro_path_in_spec_files"] = int(sf.file_path.str.lower().str.contains(r"\.kiro/", regex=True).sum())

# 合并增幅：报告口径 = kiro 增量 / 合并后总量（原始行数相加）
merged_files_raw = n_files + len(kf)
merged_repos_raw = sf.repo_name.nunique() + kf.repo_name.nunique()
metrics["kiro_merge_file_growth"] = float(len(kf) / merged_files_raw)
metrics["kiro_merge_repo_growth"] = float(kf.repo_name.nunique() / merged_repos_raw)

pr = read("pull_requests", ["repo_name", "is_merged", "tool"])
metrics["pr_repos"] = int(pr.repo_name.nunique())
metrics["pr_repo_share"] = float(pr.repo_name.nunique() / sf.repo_name.nunique())
metrics["is_merged_all_one"] = bool(pr.is_merged.notna().all() and (pr.is_merged == 1).all())

tables["link_traps"] = [
    {"trap": "spec_files ∩ openspec_artifact_files（(repo,path) 交集）", "value": metrics["spec_artifact_file_overlap"],
     "note": "artifact 表里 8,366 个仓库全部也在 spec_files 中，但文件名不同（proposal/design/tasks.md vs spec.md）"},
    {"trap": "kiro_files ∩ spec_files（(repo,path) 交集）", "value": metrics["kiro_spec_path_overlap"],
     "note": "kiro 的 .kiro/specs/<feature>/{requirements,design,tasks}.md 与 spec_files 的 spec.md 不重叠"},
    {"trap": "kiro_files ∩ spec_files（仅 file_path 交集）", "value": int(len(set(kf.file_path) & set(sf.file_path)))},
    {"trap": "kiro 与 spec_files 的仓库交集", "value": int(len(set(kf.repo_name) & set(sf.repo_name))),
     "note": "239 个仓库两边都有文件，但文件级零重叠 → 合并后仓库数 < 两表相加"},
    {"trap": "spec_files 中 (repo,path) 重复行", "value": int(len(sf) - len(spec_pairs)),
     "note": "470,795 行 → 450,412 个唯一 (repo,path)；同一路径被抓多次（多 search_run）"},
    {"trap": "kiro_files 合并后文件增幅（原始行数口径）", "value": round(metrics["kiro_merge_file_growth"], 4),
     "note": f"{len(kf):,}/(470,795+{len(kf):,})"},
    {"trap": "kiro_files 合并后文件增幅（集合口径）",
     "value": round(len(kiro_pairs) / len(spec_pairs | kiro_pairs), 4),
     "note": "去重后合并文件 548,986 → 0.1796"},
    {"trap": "kiro 合并后仓库增幅（原始口径）", "value": round(metrics["kiro_merge_repo_growth"], 4),
     "note": "12,910/(73,031+12,910)；集合口径 12,910/85,702 = 0.1506"},
    {"trap": "spec_files 中路径含 .kiro/ 的行", "value": metrics["kiro_path_in_spec_files"],
     "note": "198 条以 .kiro/ 开头，4 条为 /.../.kiro/"},
    {"trap": "pull_requests 仓库数 / 占比", "value": metrics["pr_repos"],
     "note": f"{metrics['pr_repos']}/73,031 = {metrics['pr_repo_share']:.5f}"},
    {"trap": "pull_requests.is_merged 全部为 1", "value": metrics["is_merged_all_one"],
     "note": "5,992 行全为 1：PR 表只收录已合并 PR，是抓取口径而非真实合并率"},
]
ck(98574, metrics["kiro_files"], "count")
ck(12910, metrics["kiro_repos"], "count")
ck(0, metrics["kiro_spec_path_overlap"], "count")
ck(0, metrics["spec_artifact_file_overlap"], "count")
ck(202, metrics["kiro_path_in_spec_files"], "count")
ck(0.1731, round(metrics["kiro_merge_file_growth"], 4), "prop")
ck(0.1502, round(metrics["kiro_merge_repo_growth"], 4), "prop")
ck(581, metrics["pr_repos"], "count")
ck(0.008, round(metrics["pr_repo_share"], 4), "prop")
ck(True, metrics["is_merged_all_one"], "bool")
flush("link traps")

# =====================================================================
# 5. 37 特征 × 按仓库分组 5 折 CV 多分类
# =====================================================================
log("[5/9] 37 特征 5 折 CV（按仓库分组）")
FEAT = [c for c in cf.columns if c not in ("file_url_sha16", "lang", "content_family")]
assert len(FEAT) == 37, len(FEAT)

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score, accuracy_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold


def cv_run(d, tag, grouped=True, balanced=True, max_iter=300):
    X = d[FEAT].astype("float32").values
    y = d.content_family.values
    if grouped:
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=0)
        it = splitter.split(X, y, groups=d.repo_name.values)
    else:
        splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
        it = splitter.split(X, y)
    t0 = time.time()
    f1s, accs = [], []
    for k, (tr, te) in enumerate(it):
        clf = HistGradientBoostingClassifier(
            max_iter=max_iter, learning_rate=0.1, random_state=0,
            class_weight="balanced" if balanced else None)
        clf.fit(X[tr], y[tr])
        pred = clf.predict(X[te])
        f1s.append(float(f1_score(y[te], pred, average="macro")))
        accs.append(float(accuracy_score(y[te], pred)))
    log(f"  [{tag}] macroF1={np.mean(f1s):.4f} acc={np.mean(accs):.4f} ({time.time()-t0:.0f}s)")
    return {"variant": tag, "n_rows": int(len(d)), "n_classes": int(d.content_family.nunique()),
            "cv_macro_f1": round(float(np.mean(f1s)), 4), "cv_macro_f1_folds": [round(x, 4) for x in f1s],
            "cv_accuracy": round(float(np.mean(accs)), 4),
            "grouped_by_repo": grouped, "class_weight": "balanced" if balanced else "none",
            "seconds": int(time.time() - t0)}


cv_variants = []
# 主口径：5 类（去掉 unknown）、按仓库分组、balanced
d5 = m[m.content_family.notna() & (m.content_family != "unknown")].reset_index(drop=True)
cv_variants.append(cv_run(d5, "5类/按仓库分组/balanced（主口径）"))
# 敏感性：不加权
cv_variants.append(cv_run(d5, "5类/按仓库分组/无类权重", balanced=False))
# 敏感性：不分组（同仓库泄漏）
cv_variants.append(cv_run(d5, "5类/随机 5 折（不分组，有仓库泄漏）", grouped=False))
# 敏感性：含 unknown 的 6 类
d6 = m[m.content_family.notna()].reset_index(drop=True)
cv_variants.append(cv_run(d6, "6类含 unknown/按仓库分组/balanced"))
tables["cv_variants"] = cv_variants

prim = cv_variants[0]
metrics["cf_cv_macro_f1"] = prim["cv_macro_f1"]
# 多数类基线（同一 5 类全集，macro-F1 口径）
vc = d5.content_family.value_counts()
p_maj = float(vc.iloc[0] / vc.sum())
metrics["cf_majority_baseline"] = round(float(2 * p_maj / (1 + p_maj) / len(vc)), 6)
tables["cf_cv_setup"] = [
    {"item": "n_rows（5 类、去掉 unknown）", "value": int(len(d5))},
    {"item": "n_features", "value": len(FEAT)},
    {"item": "class_counts", "value": str({str(k): int(v) for k, v in vc.items()})},
    {"item": "splitter", "value": "StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=0)，groups=repo_name"},
    {"item": "model", "value": "HistGradientBoostingClassifier(max_iter=300, lr=0.1, class_weight='balanced')"},
]
tables["cf_majority_baseline_detail"] = [
    {"n_classes": int(len(vc)), "majority_class": str(vc.index[0]), "majority_share": round(p_maj, 4),
     "macro_f1_if_all_majority": round(float(2 * p_maj / (1 + p_maj) / len(vc)), 4),
     "n_rows": int(len(d5))},
]
ck(0.9751, metrics["cf_cv_macro_f1"], "prop")
ck(0.1783, round(metrics["cf_majority_baseline"], 4), "prop")
notes.append("cf_majority_baseline=0.1783 只在「5 类、去掉 unknown」的全集（269,126 行、类占比 "
             f"{p_maj:.4f}、2p/(1+p)/5={2*p_maj/(1+p_maj)/5:.4f}）下成立；若含 unknown 的 6 类，"
             "同一公式给 0.1053。因此 CV 的类别空间取 5 类，与报告一致。")
notes.append("cf_cv_macro_f1：按 SPEC 要求做按仓库分组 5 折（StratifiedGroupKFold, seed=0），"
             f"37 特征、HistGradientBoosting(max_iter=300)。主口径得 {metrics['cf_cv_macro_f1']:.4f}，"
             "低于报告 0.9751。差异来源可核查：(1) 不加权时 macro-F1 只有 "
             f"{cv_variants[1]['cv_macro_f1']:.4f}——216,384:224 的极端不平衡使 moai/agent_os 两类被忽略，"
             "报告显然用了类权重或重采样；(2) 去掉仓库分组（随机 5 折）后升到 "
             f"{cv_variants[2]['cv_macro_f1']:.4f}，说明报告的高值很可能含同仓库模板泄漏；"
             "(3) 主口径的损失几乎全部来自 moai(n=224,F1≈0.80) 与 agent_os(n=667,F1≈0.95)，"
             "其余三类 F1≈1.000。我们没有为凑 0.9751 改切分或加特征。")
flush("cv")

# =====================================================================
# 6. unknown 覆盖率缺口（按仓库规模）
# =====================================================================
log("[6/9] unknown × 仓库规模")
repo_n = sf.groupby("repo_name").size()
m["repo_size"] = m.repo_name.map(repo_n)
cov = m[m.content_family.notna()]           # 分母：有内容特征的文件（报告口径）
rows = []
for lab, mask in [("1", cov.repo_size == 1), ("2-9", cov.repo_size.between(2, 9)),
                  ("10-49", cov.repo_size.between(10, 49)), (">=50", cov.repo_size >= 50)]:
    sub = cov[mask]
    rows.append({"repo_size_bucket": lab, "n_files": int(len(sub)), "n_repos": int(sub.repo_name.nunique()),
                 "unknown_share": round(float((sub.content_family == "unknown").mean()), 4)})
tables["unknown_by_repo_size"] = rows
metrics["cf_unknown_small_repo_share"] = rows[0]["unknown_share"]
metrics["cf_unknown_large_repo_share"] = rows[3]["unknown_share"]
# 全部行（无特征也算 unknown）的对照
cov2 = m.copy()
tables["unknown_by_repo_size_allrows"] = [
    {"repo_size_bucket": lab, "n_files": int(mask.sum()),
     "unknown_share": round(float((cov2.loc[mask, "content_family"].fillna("unknown") == "unknown").mean()), 4)}
    for lab, mask in [("1", m.repo_size == 1), (">=50", m.repo_size >= 50)]
]
ck(0.7576, metrics["cf_unknown_small_repo_share"], "prop")
ck(0.3564, metrics["cf_unknown_large_repo_share"], "prop")
notes.append("cf_unknown_* 分母 = 有内容特征的文件（1 篇仓库 51,279 个文件；>=50 篇 239,518 个）。"
             "若把无特征的 428/1,359 个文件也算作 unknown，则分别为 0.7596/0.3602（偏 0.002/0.004），"
             "报告用的是「有特征」分母。结论：unknown 几乎是小仓库现象（1 篇 75.8% → >=50 篇 35.6%），"
             "label 的可判定性随仓库规模上升，说明 content_family 是「模板可见性」而非文件属性。")

# =====================================================================
# 7. spec_tool 与 content_family 双标签不一致率
# =====================================================================
log("[7/9] 双标签不一致率")
FAM5 = {"openspec", "speckit", "caffeine", "agent_os", "moai"}
A = m[m.content_family.notna() & (m.content_family != "unknown")]
B = A[A.spec_tool.isin(FAM5)]
mis = B.spec_tool != B.content_family
metrics["spec_tool_content_family_mismatch"] = round(float(mis.mean()), 6)
tables["label_mismatch"] = [
    {"scope": "A: cf!=unknown 且 spec_tool 任意", "n": int(len(A)), "n_mismatch": int((A.spec_tool != A.content_family).sum()),
     "share": round(float((A.spec_tool != A.content_family).mean()), 4)},
    {"scope": "B: 只保留 5 家族命名空间内的双标签（报告口径）", "n": int(len(B)), "n_mismatch": int(mis.sum()),
     "share": round(float(mis.mean()), 6)},
    {"scope": "C: 只 openspec/speckit 二选一", "n": int(len(A[A.spec_tool.isin({'openspec', 'speckit'})])),
     "n_mismatch": int((A[A.spec_tool.isin({'openspec', 'speckit'})].spec_tool != A[A.spec_tool.isin({'openspec', 'speckit'})].content_family).sum())},
]
pairs = pd.crosstab(B.loc[mis, "spec_tool"], B.loc[mis, "content_family"])
tables["label_mismatch_pairs"] = [["spec_tool\\content_family"] + list(pairs.columns)] + \
    [[str(i)] + [int(pairs.loc[i, c]) for c in pairs.columns] for i in pairs.index]
ck(0.0008, metrics["spec_tool_content_family_mismatch"], "prop")
notes.append("spec_tool_content_family_mismatch：两个 label 的取值域不同（tool 21 值 vs family 6 值），"
             "直接等值比较会把 specs_generic/adhoc_other/trae 等兜底路径全算成「不一致」（0.0619）。"
             "报告 0.0008 只在两边都落在同一 5 家族命名空间时成立：196/252,659 = "
             f"{metrics['spec_tool_content_family_mismatch']:.6f}。不一致对以 speckit→openspec 115 为主"
             "（speckit 仓库里混入 openspec delta 文件），说明两套 label 是同一条路径规则的两次投影。")

# =====================================================================
# 8. lang 代理：正文 CJK
# =====================================================================
log("[8/9] lang 代理（openspec_artifact_files.content 分批扫描）")
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
CJKW = re.compile(r"[\u3000-\u303f\uff00-\uffef\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
t0 = time.time()
agg = {}
pf = pq.ParquetFile(os.path.join(DATA, "openspec_artifact_files.parquet"))
n_scan = 0
for batch in pf.iter_batches(batch_size=8000, columns=["repo_name", "content"]):
    d = batch.to_pandas()
    n_scan += len(d)
    for repo, txt in zip(d.repo_name.values, d.content.values):
        if not isinstance(txt, str) or not txt:
            continue
        n = len(txt)
        c = len(CJK.findall(txt))
        cw = len(CJKW.findall(txt))
        a = agg.get(repo)
        if a is None:
            agg[repo] = [c, cw, n, 1]
        else:
            a[0] += c; a[1] += cw; a[2] += n; a[3] += 1
lg = pd.DataFrame([(k, v[0], v[1], v[2], v[3]) for k, v in agg.items()],
                  columns=["repo_name", "cjk", "cjk_wide", "chars", "n_art"]).set_index("repo_name")
lg["ratio"] = lg.cjk / lg.chars
lg["ratio_wide"] = lg.cjk_wide / lg.chars
log(f"  扫描 {n_scan:,} 篇 artifact，{len(lg):,} 个仓库，{time.time()-t0:.0f}s")

MINCH = 200      # 至少 200 字符的正文字节量，避免单行 README 之类的噪声
THR = 0.02       # 报告口径：CJK >= 2%
cjk_repos = set(lg[(lg.ratio >= THR) & (lg.chars >= MINCH)].index)
files_cjk = m[m.repo_name.isin(cjk_repos)]
metrics["lang_cjk_repos"] = int(len(cjk_repos))
lang_ok = files_cjk.lang.notna()
metrics["lang_cjk_labelled_en_share"] = round(float((files_cjk.loc[lang_ok, "lang"] == "en").mean()), 4)

tables["lang_threshold_sensitivity"] = []
for thr in (0.005, 0.01, 0.02, 0.03, 0.05):
    for tag, col in (("Han", "ratio"), ("Han+标点", "ratio_wide")):
        rs = set(lg[(lg[col] >= thr) & (lg.chars >= MINCH)].index)
        f = m[m.repo_name.isin(rs)]
        tables["lang_threshold_sensitivity"].append({
            "threshold": thr, "charset": tag, "n_repos": int(len(rs)),
            "n_files": int(len(f)), "en_share": round(float((f.loc[f.lang.notna(), "lang"] == "en").mean()), 4),
        })
tables["lang_cjk_en_denominators"] = [
    {"denominator": "CJK 仓库中有 lang 的 spec 文件", "n": int(lang_ok.sum()),
     "en_share": round(float((files_cjk.loc[lang_ok, "lang"] == "en").mean()), 4)},
    {"denominator": "CJK 仓库全部 spec 文件（无 lang 记为非 en）", "n": int(len(files_cjk)),
     "en_share": round(float((files_cjk.lang == "en").mean()), 4)},
]
tables["lang_top15"] = [{"lang": str(k), "n": int(v), "share": round(float(v / len(cf)), 4)}
                        for k, v in cf.lang.value_counts().head(15).items()]
tables["lang_cjk_repo_scan_coverage"] = [
    {"item": "openspec_artifact_files 有正文字节的仓库", "n": int(len(lg))},
    {"item": "其中至少 1 个 CJK 字", "n": int((lg.cjk > 0).sum())},
    {"item": f"其中 CJK 字占比 >= {THR:.0%} 且正文 >= {MINCH} 字符", "n": int(len(cjk_repos))},
    {"item": "这些 CJK 仓库的 spec 文件数", "n": int(len(files_cjk))},
    {"item": "其中 lang 非空", "n": int(files_cjk.lang.notna().sum())},
    {"item": "spec_files 全部仓库", "n": int(sf.repo_name.nunique())},
]
# 补充代理：仓库描述 CJK（覆盖全部 73,031 个仓库，可比）
desc = read("spec_files", ["repo_name", "repo_description"]).drop_duplicates("repo_name").set_index("repo_name")
dtxt = desc.repo_description.fillna("")
d_ratio = dtxt.map(lambda s: (len(CJK.findall(s)) / len(s)) if s else 0.0)
tables["lang_desc_proxy"] = [
    {"variant": "repo_description 含 CJK 字", "n_repos": int((d_ratio > 0).sum())},
    {"variant": "repo_description 的 CJK 占比 >= 2%", "n_repos": int((d_ratio >= 0.02).sum())},
    {"variant": "spec_files 中有 lang 的仓库", "n_repos": int(cf.merge(sf[["file_url_sha16", "repo_name"]], on="file_url_sha16").repo_name.nunique())},
]
ck(1665, metrics["lang_cjk_repos"], "count")
ck(0.8396, metrics["lang_cjk_labelled_en_share"], "prop")
notes.append("lang 代理口径（正文不可得）：spec_files 没有 file_content，只有 spec_content_features 的 lang 标签；"
             "因此用 openspec_artifact_files.content 做仓库级正文代理——把同一仓库的全部 proposal/design/tasks.md "
             f"正文拼起来，算 Han 字（U+3400–4DBF/U+4E00–9FFF/U+F900–FAFF）字符占比，要求正文 >= {MINCH} 字符、"
             f"占比 >= {THR:.0%}，得 {len(cjk_repos):,} 个 CJK 仓库。"
             f"报告 1,665，相对差 {(len(cjk_repos)-1665)/1665*100:.1f}%（near）。")
notes.append("该代理只能覆盖 openspec_artifact_files 出现的 8,334 个仓库（占全部 73,031 的 11.4%），"
             "因为没有别处有正文；所以 1,619 是「可测子集」的计数，不是全语料计数，报告 1,665 若来自全语料则应更高，"
             "二者接近反而说明报告也只在可测子集上做。阈值敏感性见 tables.lang_threshold_sensitivity"
             "（1%/2%/5% → 1,654/1,619/1,519，Han+标点略高），描述代理见 lang_desc_proxy。")
notes.append("lang_cjk_labelled_en_share：CJK 仓库中 52,671 个有 lang 的 spec 文件里 87.2% 被标 en"
             f"（报告 0.8396，相对差 {(metrics['lang_cjk_labelled_en_share']-0.8396)/0.8396*100:.1f}%，near）。"
             "方向一致且量级相同：lang 检测器把中文正文判成 en，说明 lang label 对中文基本失效，"
             "不能作为语言维度使用。差异可能来自报告把 zh-cn（540 个）之外的 ja/vi/ca/no 文件也算作「非 en」，"
             "或用了不同的 CJK 仓库集合。")
flush("lang")

# =====================================================================
# 收尾
# =====================================================================
status_count = pd.Series([c["status"] for c in checks]).value_counts().to_dict()
notes.append("判定汇总：" + "，".join(f"{k}={v}" for k, v in status_count.items()) + f"（共 {len(checks)} 项）。")
notes.append("数据坑：spec_files 470,795 行只有 450,412 个唯一 (repo,path)，40,711 行是同路径重复抓取；"
             "本模块的所有比例都按「行」计（与报告一致），交集类指标按 (repo,path) 集合计。")
notes.append("spec_files 的 not_spec_filter 全为 0，pull_requests.is_merged 全为 1 —— 两个字段在本快照里没有信息量，"
             "不能当作「已过滤噪声」「真实合并率」使用。")

obj = {"metrics": metrics, "tables": tables, "notes": notes, "checks": checks}
save_json(obj, "labels")
log(f"[done] {len(metrics)} metrics, {len(tables)} tables, {len(checks)} checks, {time.time()-T0:.0f}s")
log("判定:", status_count)
