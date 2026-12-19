# -*- coding: utf-8 -*-
"""01_build_master.py —— 构建文件级 / 仓库级 / 变更级 / PR 级主表。

输入：data/*.parquet
输出：
    out/master_files.parquet     一行一个 spec 文件（含派生时间量、V3/V4 原料）
    out/master_repos.parquet     一行一个仓库
    out/change_level.parquet     一行一个 OpenSpec 变更目录（V3 兑现率）
    out/pr_level.parquet         一行一个 PR（耦合、合并时长、簿记）
    out/build_diagnostics.json   建表自检信息
"""
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DATA, OUT, RES, Tsnap, Tcut, DAY, log, read, save_json)

D = os.path.join(OUT, "master_files.parquet")

# ------------------------------------------------------------------ 1. spec_files
log("[1/6] 读取 spec_files")
cols = [
    "file_url_sha16", "file_url", "file_path", "file_name", "repo_name", "repo_id",
    "repo_created_at", "repo_pushed_at", "repo_language", "repo_stars", "repo_forks",
    "repo_archived", "repo_size_kb", "repo_default_branch",
    "file_first_commit_at", "file_last_commit_at", "file_total_commits",
    "file_content_bytes", "content_fetch_status", "commit_history_status",
    "spec_tool", "spec_role", "has_tasks", "has_plan", "has_proposal", "has_design",
    "n_linked_prs", "n_linked_issues", "n_sibling_docs", "n_code_links",
]
sf = read("spec_files", cols)
log("  shape", sf.shape)

for c in ["file_first_commit_at", "file_last_commit_at", "repo_created_at", "repo_pushed_at"]:
    sf[c] = pd.to_datetime(sf[c], errors="coerce", utc=True)
# 脏时间戳：2032 年（6 条）
dirty_last = sf.file_last_commit_at > Tcut
log("  dirty last-commit (>Tcut):", int(dirty_last.sum()))
sf.loc[dirty_last, "file_last_commit_at"] = pd.NaT

sf["age"] = (Tsnap - sf.file_first_commit_at).dt.total_seconds() / DAY
sf["age_last"] = (Tsnap - sf.file_last_commit_at).dt.total_seconds() / DAY

# ------------------------------------------------------------------ 2. commits
log("[2/6] 读取 spec_file_commits 并聚合")
cm = read("spec_file_commits", ["file_url_sha16", "seq_from_oldest", "commit_sha",
                                "authored_at", "author_login", "message", "parents"])
cm["ts"] = pd.to_datetime(cm.authored_at, errors="coerce", utc=True)
n_dirty = int((cm.ts > Tcut).sum())
cm = cm[cm.ts.notna() & (cm.ts <= Tcut)].copy()
log("  rows", len(cm), "dropped dirty/future", n_dirty, "files", cm.file_url_sha16.nunique())

msg = cm.message.fillna("")
cm["is_merge"] = cm.parents.fillna("").str.contains(" ")
cm["is_conventional"] = msg.str.match(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+?\))?!?:\s", case=False)
cm["is_ai_coauthor"] = msg.str.contains(
    r"(?i)co-authored-by:[^\n]*(claude|copilot|cursor|gpt|gemini|codex|aider|windsurf|devin|amazon q|tabnine)",
    regex=True, na=False)
cm["msg_len"] = msg.str.len()

g = cm.groupby("file_url_sha16", sort=False)
agg = pd.DataFrame({
    "n_seq": g.commit_sha.nunique(),
    "t1_seq": g.ts.min(),
    "tn_seq": g.ts.max(),
    "n_authors": g.author_login.nunique(),
    "n_merge": g.is_merge.sum(),
    "n_conventional": g.is_conventional.sum(),
    "n_ai": g.is_ai_coauthor.sum(),
    "msg_len_first": g.msg_len.first(),
})
agg["t1_seq"] = pd.to_datetime(agg.t1_seq, utc=True)
agg["tn_seq"] = pd.to_datetime(agg.tn_seq, utc=True)

# N(delta)：首提交后 delta 天内发生的编辑数（含首提交本身）
t1map = agg["t1_seq"]
cm = cm.join(t1map, on="file_url_sha16", rsuffix="_first")
cm["dt_days"] = (cm.ts - cm.t1_seq).dt.total_seconds() / DAY
for d in (7, 30, 90):
    agg[f"N{d}"] = cm.assign(hit=(cm.dt_days <= d)).groupby("file_url_sha16").hit.sum()

# 首次提交所在 commit 的批量规模（同一 commit 触达的不同 spec 文件数）
sha_n = cm.drop_duplicates(["commit_sha", "file_url_sha16"]).groupby("commit_sha").file_url_sha16.nunique()
first = cm.sort_values("seq_from_oldest").drop_duplicates("file_url_sha16").set_index("file_url_sha16")
agg["batch_size"] = first.commit_sha.map(sha_n)
agg["seq_ok"] = first.seq_from_oldest.eq(1)

# ------------------------------------------------------------------ 3. merge + 内容特征
log("[3/6] 合并内容特征")
m = sf.merge(agg, left_on="file_url_sha16", right_index=True, how="left")
cf = read("spec_content_features")
keep = ["file_url_sha16", "n_bytes", "n_lines", "n_words", "n_headings", "max_heading_depth",
        "n_code_fences", "n_mermaid", "n_tables", "n_links", "n_images", "n_list_items",
        "n_checkboxes", "n_checked", "n_shall", "n_gherkin", "n_scenario_blocks",
        "n_delta_headers", "n_needs_clarification", "n_todo",
        "has_ears", "has_gherkin", "has_user_story", "has_requirements", "has_acceptance_criteria",
        "has_user_scenarios", "has_non_goals", "has_out_of_scope", "has_overview",
        "has_success_criteria", "has_edge_cases", "has_open_questions", "has_dependencies",
        "has_purpose", "has_mandatory_marker", "is_tiny", "has_unfilled_placeholder",
        "has_lorem", "lang", "content_family"]
m = m.merge(cf[keep], on="file_url_sha16", how="left")

# ------------------------------------------------------------------ 4. 派生时间量
log("[4/6] 派生时间量")
m["span"] = (m.tn_seq - m.t1_seq).dt.total_seconds() / DAY
m["span_file"] = (m.file_last_commit_at - m.file_first_commit_at).dt.total_seconds() / DAY
m["elr"] = np.where(m.age > 0, np.clip(m.span / m.age, 0, 1), np.nan)
m["n"] = m.n_seq
m["a1"] = 1 - m.elr
m["a2"] = m.N7 / m.n
m["a3"] = m.N30 / m.n
m["staleness_days"] = np.maximum(0.0, (m.repo_pushed_at - m.tn_seq).dt.total_seconds() / DAY)
m["staleness"] = np.log1p(m.staleness_days)
m["v5_1"] = np.log1p(m.n_words)
m["v5_2"] = np.log1p(m.n_headings)
m["v5_3"] = np.log1p(m.n_list_items)
m["v5_4"] = np.log1p(m.n_code_fences)
m["v5_5"] = np.log1p(m.n_tables)
m["alive90"] = ((m.file_total_commits >= 2) & (m.age_last <= 90)).astype("Int64")
m["frozen30"] = np.where(m.age >= 120, (m.span <= 30).astype(float), np.nan)
m["frozen90"] = np.where(m.age >= 365, (m.span <= 90).astype(float), np.nan)

# ------------------------------------------------------------------ 5. 路径分类 / V3 / V4
log("[5/6] 路径分类与 V3/V4 原料")
pl = m.file_path.str.lower()
pat_arch = re.compile(r"openspec/changes/archive/([^/]+)/specs/([^/]+)/spec\.md$", re.I)
pat_liv = re.compile(r"openspec/specs/([^/]+)/spec\.md$", re.I)
pat_prop = re.compile(r"openspec/changes/([^/]+)/specs/([^/]+)/spec\.md$", re.I)
pat_cd = re.compile(r"^(.*openspec/changes/(?:archive/)?[^/]+)/specs/[^/]+/spec\.md$", re.I)

kind = np.where(pl.str.contains(r"openspec/changes/archive/[^/]+/specs/[^/]+/spec\.md$", regex=True), "openspec_archived_delta",
        np.where(pl.str.contains(r"openspec/specs/[^/]+/spec\.md$", regex=True), "openspec_living",
        np.where(pl.str.contains(r"openspec/changes/[^/]+/specs/[^/]+/spec\.md$", regex=True), "openspec_proposed_delta",
        np.where(pl.str.contains(r"/\.kiro/", regex=True), "kiro", "other"))))
m["path_kind"] = kind

# V3: change dir
m["change_dir"] = [pat_cd.match(p).group(1) if pat_cd.match(p) else None for p in m.file_path]

# V4: archive date + capability
arch_dir, cap = [], []
for p in m.file_path:
    mo = pat_arch.search(p)
    if mo:
        arch_dir.append(mo.group(1))
        cap.append(mo.group(2))
    else:
        arch_dir.append(None)
        cap.append(None)
m["archive_dir"] = arch_dir
m["arch_cap"] = cap
m["archive_date"] = pd.to_datetime(
    [re.match(r"^(\d{4}-\d{2}-\d{2})", d).group(1) if d and re.match(r"^(\d{4}-\d{2}-\d{2})", d) else None
     for d in arch_dir], errors="coerce", utc=True)

liv = m[m.path_kind == "openspec_living"].copy()
liv["liv_cap"] = [pat_liv.search(p).group(1) if pat_liv.search(p) else None for p in liv.file_path]
liv_last = liv.dropna(subset=["liv_cap", "file_last_commit_at"]).groupby(["repo_name", "liv_cap"]).file_last_commit_at.max()
liv_last.index.names = ["repo_name", "arch_cap"]
m = m.merge(liv_last.rename("cap_last_commit"), on=["repo_name", "arch_cap"], how="left")
m["lag_days"] = (m.cap_last_commit - m.archive_date).dt.total_seconds() / DAY
valid = (m.path_kind == "openspec_archived_delta") & m.archive_date.notna() & m.arch_cap.notna()
al = m.lag_days.abs()
acc = pd.Series(np.nan, index=m.index)
acc[valid & m.cap_last_commit.isna()] = 0.0
has = valid & m.cap_last_commit.notna() & al.notna()
acc[has & (al <= 3)] = 3.0
acc[has & (al > 3) & (al <= 30)] = 2.0
acc[has & (al > 30)] = 1.0
m["acc"] = acc
m["arch_cap_name"] = m["arch_cap"]

# ------------------------------------------------------------------ 5b. change_level（V3）
log("[5b] 变更级兑现表")
cr = read("openspec_code_refs", ["repo_name", "artifact_path", "code_path", "task_done",
                                 "exists_at_anchor", "resolved_path"])
cr["change_dir"] = cr.artifact_path.str.rsplit("/", n=1).str[0]
cr["exists"] = cr.exists_at_anchor.where(cr.exists_at_anchor.isin([0, 1]))
chk = cr.dropna(subset=["exists"])
ch = chk.groupby(["repo_name", "change_dir"]).apply(
    lambda d: pd.Series({
        "n_refs": len(d),
        "n_checkable": int(d.exists.notna().sum()),
        "n_exists": int((d.exists == 1).sum()),
        "realization": float((d.exists == 1).sum() / max(1, d.exists.notna().sum())),
        "n_done_checkable": int(((d.task_done == 1) & d.exists.notna()).sum()),
        "n_done_missing": int(((d.task_done == 1) & (d.exists == 0)).sum()),
        "ghost_rate": float(((d.task_done == 1) & (d.exists == 0)).sum() / max(1, ((d.task_done == 1) & d.exists.notna()).sum())),
        "n_done": int((d.task_done == 1).sum()),
    }), include_groups=False).reset_index()
log("  changes with refs:", len(ch), "repos:", ch.repo_name.nunique())
ch.to_parquet(os.path.join(OUT, "change_level.parquet"), index=False)

m = m.merge(ch, on=["repo_name", "change_dir"], how="left")
m["b1"] = m.realization
m["b2"] = -m.ghost_rate

# 变更级 tasks.md 完成率（V3 第三指标，原始报告使用）
oa = read("openspec_artifact_files", ["repo_name", "file_path", "kind", "n_tasks", "n_tasks_done", "n_code_refs"])
tasks = oa[(oa.kind.str.lower() == "tasks.md") & (oa.n_tasks > 0)].copy()
tasks["change_dir"] = tasks.file_path.str.rsplit("/", n=1).str[0]
tasks["task_completion"] = tasks.n_tasks_done / tasks.n_tasks
tp = tasks.groupby(["repo_name", "change_dir"]).task_completion.max()
m = m.merge(tp.rename("task_completion"), on=["repo_name", "change_dir"], how="left")
log("  change dirs with tasks:", len(tp))

# ------------------------------------------------------------------ 6. repo 级 + PR
log("[6/6] 仓库级与 PR 级")
repo = m.groupby("repo_name").agg(
    n_spec_files=("file_url_sha16", "count"),
    n_multi=("file_total_commits", lambda s: int((s >= 2).sum())),
    n_heavy=("file_total_commits", lambda s: int((s >= 5).sum())),
    n_single=("file_total_commits", lambda s: int((s == 1).sum())),
    n_openspec=("path_kind", lambda s: int(s.str.startswith("openspec").sum())),
    n_living=("path_kind", lambda s: int((s == "openspec_living").sum())),
    n_archived=("path_kind", lambda s: int((s == "openspec_archived_delta").sum())),
    n_proposed=("path_kind", lambda s: int((s == "openspec_proposed_delta").sum())),
    n_commits_sum=("file_total_commits", "sum"),
    repo_pushed_at=("repo_pushed_at", "first"),
    repo_created_at=("repo_created_at", "first"),
    repo_stars=("repo_stars", "first"),
    repo_language=("repo_language", "first"),
    repo_size_kb=("repo_size_kb", "first"),
    repo_archived=("repo_archived", "first"),
)
repo["share_multi"] = repo.n_multi / repo.n_spec_files
repo["share_heavy"] = repo.n_heavy / repo.n_spec_files
repo["share_single"] = repo.n_single / repo.n_spec_files
repo.to_parquet(os.path.join(OUT, "master_repos.parquet"))
log("  repos:", len(repo))

pr = read("pull_requests")
pf = read("pr_files")
pf["is_specdir"] = pf.is_specdir.astype(int)
pf["is_renamed"] = pf.change_status.str.lower().eq("renamed")
# 归档簿记：spec 目录改动中 rename 的占比（PR 级）
tmp = pf[pf.is_specdir == 1].groupby(["repo_name", "pr_number"]).agg(
    pf_n_specdir=("id", "count"), pf_n_specdir_renamed=("is_renamed", "sum")).reset_index()
pr = pr.merge(tmp, on=["repo_name", "pr_number"], how="left")
pr["has_spec"] = (pr.n_spec_files > 0)
pr["has_code"] = (pr.touches_code > 0) | (pr.n_code_files > 0)
pr["coupled"] = (pr.has_spec & pr.has_code).astype(int)
pr["pure_spec"] = (pr.has_spec & ~pr.has_code).astype(int)
pr["merge_minutes"] = (pd.to_datetime(pr.merged_at, errors="coerce", utc=True) -
                       pd.to_datetime(pr.created_at, errors="coerce", utc=True)).dt.total_seconds() / 60
pr["specdir_rename_share"] = pr.pf_n_specdir_renamed / pr.pf_n_specdir.replace(0, np.nan)
pr.to_parquet(os.path.join(OUT, "pr_level.parquet"))
log("  PRs:", len(pr), "spec PRs:", int(pr.has_spec.sum()))

# ------------------------------------------------------------------ 保存 + 自检
m.to_parquet(D, index=False)
diag = {
    "spec_files": int(len(m)),
    "history_ok": int(m.file_total_commits.gt(0).sum()),
    "dated_age_gt0": int((m.age > 0).sum()),
    "age_ge120": int((m.age >= 120).sum()),
    "age_ge365": int((m.age >= 365).sum()),
    "multi_commit": int(m.file_total_commits.ge(2).sum()),
    "single_commit": int(m.file_total_commits.eq(1).sum()),
    "empty_history": int(m.file_total_commits.eq(0).sum()),
    "path_kind": m.path_kind.value_counts().to_dict(),
    "content_join": int(m.n_words.notna().sum()),
    "v3_files": int(m.realization.notna().sum()),
    "v4_files": int(m.acc.notna().sum()),
    "change_level_rows": int(len(ch)),
    "pr_rows": int(len(pr)),
    "span_vs_file_gt1d": int(((m.span - m.span_file).abs() > 1).sum()),
    "span_vs_file_gt1d_share": float(((m.span - m.span_file).abs() > 1).mean()),
}
save_json(diag, "build_diagnostics")
log("完成:", diag)
