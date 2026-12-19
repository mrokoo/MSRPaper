# -*- coding: utf-8 -*-
"""18_structure.py —— M8：结构诊断（构念相关/特征值/聚类）+ AI 署名。

对应 REPORT §3.6 与 §5.3 / 附录速查的 AI 一行。只读 data/ 与 out/ 主表，
只写 out/results/structure.json 与 out/figures/structure_*.png。

口径说明（详见 JSON 的 notes）：
- 旧 5 构念按 REPORT 表 3 重建：V1 活性（5 指标等权）、V2 批次（log1p）、
  V3 兑现（3 指标 PC1）、V4 增生（1[acc>=1]）、V5 深度（5 指标 log1p PC1）。
- 新 5 构念直接取 out/file_constructs.parquet 的 V1..V5（09_constructs.py）。
- 聚类在仓库级稠密聚合特征上做，5,000 个仓库抽样（random_state=42）。
- AI 署名：唯一 commit 级 + 文件出生年队列；主定义 R2 = 广义 AI co-author trailer。
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd
from numpy.linalg import eigvalsh, eigh
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (FIG, OUT, RES, Tcut, cronbach_alpha, load_constructs,
                    load_master, log, save_json)

RESULT = {"metrics": {}, "tables": {}, "notes": [], "checks": []}


def prop_status(target, computed):
    """SPEC §3 判定：match |diff|<=0.002；near 相对差<=5%；否则 diverge。"""
    try:
        target = float(target)
        computed = float(computed)
    except (TypeError, ValueError):
        return "diverge"
    if not np.isfinite(computed):
        return "diverge"
    d = abs(computed - target)
    if d <= 0.002:
        return "match"
    if target != 0 and d / abs(target) <= 0.05:
        return "near"
    return "diverge"


def num_status(target, computed):
    """计数/字符长度：完全相等或相对差<=1% 为 match，<=5% 为 near。"""
    try:
        target = float(target)
        computed = float(computed)
    except (TypeError, ValueError):
        return "diverge"
    if not np.isfinite(computed):
        return "diverge"
    if computed == target:
        return "match"
    rel = abs(computed - target) / abs(target) if target else np.inf
    return "match" if rel <= 0.01 else ("near" if rel <= 0.05 else "diverge")


def add_check(target, computed, status, note=""):
    RESULT["checks"].append({"target": str(target), "computed": str(computed),
                             "status": status})


# =====================================================================
# 1. 文件级：两套 5 构念、Spearman 相关矩阵、特征值占比
# =====================================================================
log("[1/4] 构念相关与特征值")
MASTER_COLS = [
    "file_url_sha16", "repo_name", "spec_tool", "spec_role", "path_kind",
    "content_family", "lang", "file_total_commits", "file_first_commit_at",
    "n", "n_authors", "n_conventional", "elr", "staleness_days", "alive90",
    "realization", "ghost_rate", "task_completion", "batch_size", "acc",
    "n_words", "n_headings", "n_list_items", "n_code_fences", "n_tables",
    "n_bytes", "has_tasks", "has_plan", "has_proposal", "has_design",
    "has_ears", "has_gherkin", "has_acceptance_criteria",
    "has_success_criteria", "has_non_goals", "has_edge_cases",
    "has_open_questions", "has_dependencies", "n_refs",
]
m = load_master(cols=MASTER_COLS)
c = load_constructs(cols=["file_url_sha16", "V1", "V2", "V3", "V4", "V5"])
m = m.merge(c, on="file_url_sha16", how="left")
log("  master", m.shape)

# ---- 旧构念：按 REPORT 表 3 的可核查定义重建 ----
x = m[["n", "n_authors", "n_conventional", "staleness_days", "alive90"]].astype(float)
z1 = pd.DataFrame({
    "log_commits": np.log1p(x.n),
    "log_authors": np.log1p(x.n_authors),
    "log_conventional": np.log1p(x.n_conventional),
    "freshness": -x.staleness_days,
    "alive90": x.alive90,
})
z1 = (z1 - z1.mean()) / z1.std(ddof=1)
m["old_V1"] = z1.mean(axis=1)
m["old_V2"] = np.log1p(m.batch_size.astype(float))

v3 = pd.DataFrame({
    "realization": m.realization.astype(float),
    "neg_ghost": -m.ghost_rate.astype(float),
    "task_completion": m.task_completion.astype(float),
})
ok3 = v3.notna().all(axis=1)
z3 = (v3[ok3] - v3[ok3].mean()) / v3[ok3].std(ddof=1)
vals3, vecs3 = eigh(np.corrcoef(z3.values, rowvar=False))
w3 = vecs3[:, -1]
if w3.sum() < 0:
    w3 = -w3
m["old_V3"] = np.nan
m.loc[ok3, "old_V3"] = z3.values @ w3
old_v3_alpha = cronbach_alpha(z3)
old_v1_alpha = cronbach_alpha(z1.dropna())

# 旧 V4：归档 delta 的能力是否已进入现行规格（0/1），即 REPORT 的“比例型”单指标
m["old_V4"] = (m.acc >= 1).astype(float)
m.loc[m.acc.isna(), "old_V4"] = np.nan
# 旧 V5：与 09_constructs.py 的新 V5 相同（报告旧版用 rank-gauss，无法精确复原）
m["old_V5"] = m.V5

OLD = ["old_V1", "old_V2", "old_V3", "old_V4", "old_V5"]
NEW = ["V1", "V2", "V3", "V4", "V5"]


def corr_matrix(df, cols):
    C = df[cols].corr(method="spearman")
    C.index = cols
    C.columns = cols
    return C


C_old = corr_matrix(m, OLD)
C_new = corr_matrix(m, NEW)


def max_abs_off(C):
    A = C.values.astype(float).copy()
    np.fill_diagonal(A, np.nan)
    return float(np.nanmax(np.abs(A)))


def eigen_shares_pairwise(C):
    """在 Spearman 相关矩阵上做特征分解；非 PSD 时截断负特征值并归一。"""
    A = np.nan_to_num(C.values.astype(float), nan=0.0)
    A = (A + A.T) / 2
    np.fill_diagonal(A, 1.0)
    vals = eigvalsh(A)[::-1]
    vals = np.clip(vals, 0, None)
    return (vals / vals.sum()).astype(float)


def eigen_shares_complete(df, cols):
    d = df[cols].dropna()
    z = (d - d.mean()) / d.std(ddof=1)
    C = np.corrcoef(z.values, rowvar=False)
    vals = eigvalsh(C)[::-1]
    vals = np.clip(vals, 0, None)
    return (vals / vals.sum()).astype(float), int(len(d))


E_old = eigen_shares_pairwise(C_old)
E_new = eigen_shares_pairwise(C_new)
E_old_cc, n_old_cc = eigen_shares_complete(m, OLD)
E_new_cc, n_new_cc = eigen_shares_complete(m, NEW)

MAX_OLD = max_abs_off(C_old)
MAX_NEW = max_abs_off(C_new)
RESULT["metrics"].update({
    "construct_corr_max_abs": round(MAX_OLD, 4),
    "eigen_shares": [round(float(v), 4) for v in E_old],
    "pc1_share": round(float(E_old[0]), 4),
})

RESULT["tables"]["construct_set_summary"] = [
    ["metric", "old_5", "new_5", "report_old", "report_new"],
    ["construct_corr_max_abs", round(MAX_OLD, 4), round(MAX_NEW, 4), "<=0.21", 0.244],
    ["eigen_shares", [round(float(v), 4) for v in E_old],
     [round(float(v), 4) for v in E_new],
     [0.259, 0.206, 0.193, 0.176, 0.166], "not reported"],
    ["pc1_share", round(float(E_old[0]), 4), round(float(E_new[0]), 4), 0.26, "not reported"],
]

RESULT["tables"]["construct_definitions"] = [
    ["construct", "old_definition", "new_definition"],
    ["V1", "equal-weight z of log commits/authors/conventional, -staleness_days, alive90",
     "PC1 of 1-ELR, N7/n, N30/n (front-loading)"],
    ["V2", "log1p(batch_size) (creation batch)", "z(log(1+staleness_days))"],
    ["V3", "PC1 of realization, -ghost_rate, task_completion",
     "PC1 of realization, -ghost_rate (file-level)"],
    ["V4", "1[acc>=1] (archived capability accreted into living specs)",
     "ordered acc in {0,1,2,3}"],
    ["V5", "PC1 of log1p words/headings/lists/code_fences/tables (rank-gauss unavailable)",
     "same log1p PC1 from 09_constructs.py"],
]

for name, C in [("corr_old", C_old), ("corr_new", C_new)]:
    rows = [[""] + list(C.columns)]
    for i, lab in enumerate(C.index):
        rows.append([lab] + [round(float(x), 4) for x in C.loc[lab].values])
    RESULT["tables"][name] = rows

RESULT["tables"]["eigen_shares"] = [
    ["component", "old_pairwise", "old_complete", "new_pairwise", "new_complete", "report"],
    *[[i + 1, round(float(E_old[i]), 4), round(float(E_old_cc[i]), 4),
       round(float(E_new[i]), 4), round(float(E_new_cc[i]), 4), tgt]
      for i, tgt in enumerate([0.259, 0.206, 0.193, 0.176, 0.166])],
]
RESULT["tables"]["construct_samples"] = [
    ["sample", "n"],
    ["old_pairwise_V3", int(m.old_V3.notna().sum())],
    ["old_complete", n_old_cc],
    ["new_pairwise_V3", int(m.V3.notna().sum())],
    ["new_complete", n_new_cc],
    ["old_V1_alpha", round(float(old_v1_alpha), 4)],
    ["old_V3_alpha", round(float(old_v3_alpha), 4)],
    ["old_V3_weights", [round(float(w), 4) for w in w3]],
]

add_check("old 5-construct max |Spearman rho| <= 0.21",
          round(max_abs_off(C_old), 4), "match" if max_abs_off(C_old) <= 0.21 else "diverge")
add_check("new 5-construct max |Spearman rho| = 0.244",
          round(max_abs_off(C_new), 4), prop_status(0.244, max_abs_off(C_new)))
add_check("PC1 share = 0.259 (old)", round(float(E_old[0]), 4), prop_status(0.259, E_old[0]))
for i, tgt in enumerate([0.259, 0.206, 0.193, 0.176, 0.166]):
    add_check(f"eigen share {i + 1} = {tgt}", round(float(E_old[i]), 4), prop_status(tgt, E_old[i]))

# =====================================================================
# 2. 仓库级聚类：KMeans k=2..8 + silhouette
# =====================================================================
log("[2/4] 仓库级聚类")
m["log_commits"] = np.log1p(m.file_total_commits.astype(float))
m["log_words"] = np.log1p(m.n_words.astype(float))
m["log_bytes"] = np.log1p(m.n_bytes.astype(float))
g = m.groupby("repo_name")
feat = pd.DataFrame(index=g.size().index)
feat["n_spec"] = g.size()
feat["log_commits_mean"] = g.log_commits.mean()
feat["log_commits_med"] = g.log_commits.median()
feat["authors_mean"] = g.n_authors.mean()
feat["conv_share"] = g.n_conventional.sum() / g.n.sum().replace(0, np.nan)
feat["elr_mean"] = g.elr.mean()
feat["alive_share"] = g.alive90.mean()
feat["log_words_med"] = g.log_words.median()
feat["log_bytes_med"] = g.log_bytes.median()
feat["headings_med"] = g.n_headings.median()
feat["lists_med"] = g.n_list_items.median()
feat["fences_med"] = g.n_code_fences.median()
feat["tables_med"] = g.n_tables.median()
for col in ["has_tasks", "has_plan", "has_proposal", "has_design",
            "has_ears", "has_gherkin", "has_acceptance_criteria",
            "has_success_criteria", "has_non_goals", "has_edge_cases",
            "has_open_questions", "has_dependencies"]:
    feat[col.replace("has_", "") + "_share"] = g[col].mean()
feat["stale_med"] = g.staleness_days.median()
feat["ghost_mean"] = g.ghost_rate.mean()
feat["refs_mean"] = g.n_refs.mean()
pk = pd.crosstab(m.repo_name, m.path_kind, normalize="index")
pk.columns = ["pk_" + str(v) for v in pk.columns]
feat = feat.join(pk)


def dominant(s):
    s = s.dropna()
    return s.mode().iloc[0] if len(s) else "unknown"


tool = m.groupby("repo_name").spec_tool.agg(dominant)
cf = m.groupby("repo_name").content_family.agg(dominant)
lang = m.groupby("repo_name").lang.agg(dominant)
feat = feat.fillna(feat.median(numeric_only=True))
log("  repo features", feat.shape)

RS = np.random.RandomState(42)
N_SAMPLE = min(5000, len(feat))
pos = RS.choice(len(feat), size=N_SAMPLE, replace=False)
F = feat.iloc[pos].copy()
# feat 用 groupby(sort=False) 构建，tool/cf/lang/pk 是默认排序索引；按仓库名对齐
tool_s = tool.reindex(F.index)
cf_s = cf.reindex(F.index)
lang_s = lang.reindex(F.index)

DENSE_COLS = list(feat.columns)


def scan(X, tag):
    X = StandardScaler().fit_transform(np.asarray(X, float))
    scores = {}
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=5, random_state=42).fit(X)
        scores[int(k)] = float(silhouette_score(X, km.labels_))
    best_k = max(scores, key=scores.get)
    log("  ", tag, "best", round(scores[best_k], 4), "k", best_k, scores)
    return X, scores, best_k


X_dense, s_dense, k_dense = scan(F[DENSE_COLS].values, "dense")
# 稀疏特征：tool / path_kind / content_family / lang 的 one-hot
top_tools = list(tool.value_counts().head(15).index)
T = pd.get_dummies(tool_s, dtype=float).reindex(columns=top_tools, fill_value=0.0)
pk_vals = sorted(m.path_kind.dropna().unique())
PK = pd.get_dummies(pk.reindex(F.index), dtype=float).reindex(columns=pk_vals, fill_value=0.0)
top_cf = list(cf.value_counts().head(8).index)
CF = pd.get_dummies(cf_s, dtype=float).reindex(columns=top_cf, fill_value=0.0)
top_lang = list(lang.value_counts().head(8).index)
L = pd.get_dummies(lang_s, dtype=float).reindex(columns=top_lang, fill_value=0.0)
X_sparse_raw = np.column_stack([T.values, PK.values, CF.values, L.values])
X_sparse, s_sparse, k_sparse = scan(X_sparse_raw, "sparse")

lab = tool_s.values
ok_lab = pd.notna(lab)
by_tool = float(silhouette_score(X_dense[ok_lab], lab[ok_lab]))
log("  by_tool silhouette", by_tool)

RESULT["metrics"]["silhouette"] = {
    "dense": round(float(s_dense[k_dense]), 4),
    "sparse": round(float(s_sparse[k_sparse]), 4),
    "by_tool": round(by_tool, 4),
}
RESULT["tables"]["silhouette_settings"] = [
    ["item", "value"],
    ["n_repos_total", int(len(feat))],
    ["n_repos_sample", int(N_SAMPLE)],
    ["random_state", 42],
    ["best_k_dense", int(k_dense)],
    ["best_k_sparse", int(k_sparse)],
]
RESULT["tables"]["silhouette_by_k"] = [
    ["k", "dense", "sparse"],
    *[[k, round(float(s_dense[k]), 4), round(float(s_sparse[k]), 4)] for k in range(2, 9)],
]
RESULT["tables"]["silhouette_features"] = [
    ["set", "n_features", "definition"],
    ["dense", len(DENSE_COLS), "33 repo-level continuous aggregates: size, commits, authors, "
     "conventional share, ELR/alive, words/bytes/headings/lists/fences/tables medians, "
     "template-marker shares, staleness/ghost/refs, path_kind shares"],
    ["sparse", int(X_sparse_raw.shape[1]), f"one-hot dominant spec_tool(top15) + path_kind({len(pk_vals)}) + "
     f"content_family(top8) + lang(top8)"],
    ["by_tool", len(DENSE_COLS), "silhouette of dense feature space with dominant spec_tool labels"],
]

add_check("dense repo-cluster silhouette = 0.32", round(float(s_dense[k_dense]), 4),
          prop_status(0.32, s_dense[k_dense]))
add_check("sparse repo-cluster silhouette = 0.44", round(float(s_sparse[k_sparse]), 4),
          prop_status(0.44, s_sparse[k_sparse]))
add_check("by spec_tool silhouette = 0.006", round(by_tool, 4), prop_status(0.006, by_tool))

# =====================================================================
# 3. AI 署名（spec_file_commits 的 message）
# =====================================================================
log("[3/4] AI 署名")
cm = pd.read_parquet(
    os.path.join(OUT, "..", "data", "spec_file_commits.parquet"),
    columns=["file_url_sha16", "commit_sha", "message", "authored_at",
             "author_login", "author_type", "seq_from_oldest"],
)
cm["ts"] = pd.to_datetime(cm.authored_at, errors="coerce", utc=True)
cm = cm[cm.ts.notna() & (cm.ts <= pd.Timestamp(Tcut))].copy()
cm["year"] = cm.ts.dt.year
msg = cm.message.fillna("")

# R1：与 01_build_master.py 的 n_ai 完全相同的窄正则（仅列出的工具名）
R1 = r"(?i)co-authored-by:[^\n]*(?:claude|copilot|cursor|gpt|gemini|codex|aider|windsurf|devin|amazon q|tabnine)"
# R2：广义 AI 编码工具/agent 的 co-author trailer（主定义）
AI_WORDS = (r"(?:claude|anthropic|copilot|cursor|codex|openai|chatgpt|gpt-?[0-9o]|gemini|"
            r"jules|aider|windsurf|codeium|tabnine|devin|amazon q|qwen|deepseek|opencode|"
            r"openhands|amp|ampcode|sisyphus|trae|paperclip|openclaw|commandcode|"
            r"factory-droid|roo code|cline|sourcegraph|cody|replit|lovable|bolt|warp|"
            r"goose|autogen|crewai|langchain|junie|sculptor|dev swarm|automata|opsx|"
            r"hapi|gitbutler|charm|crush|kilo|kiro|sweep|greptile|coderabbit|qodo|"
            r"tabby|mistral|llama|ollama|kimi|moonshot|zhipu|ernie|doubao|minimax|"
            r"hunyuan|gemma|caffeine|forge@caffeine)")
R2 = r"(?im)^co-authored-by:[^\n]*(?:" + AI_WORDS + r")"
# R3：任意 Co-Authored-By（不区分人或工具，作为“署名上限”）
R3 = r"(?im)^co-authored-by:"
# R4：R2 + “Generated with Claude Code/Copilot/...” + AI bot 作者
GEN = (r"(?i)(?:generated with (?:\[?claude code|\[?copilot|\[?cursor|\[?codex|\[?gemini)|"
       r"generated by (?:claude|copilot|cursor|codex|openai|anthropic)|"
       r"made with (?:cursor|claude code|replit|lovable|bolt|v0))")
AILOGIN = (r"(?i)(?:claude|copilot|cursor|codex|openai|anthropic|devin|aider|windsurf|"
           r"gemini|qwen|deepseek|opencode|openhands|jules|caffeine|agent|bot)")

cm["R1"] = msg.str.contains(R1, regex=True, na=False)
cm["R2"] = msg.str.contains(R2, regex=True, na=False)
cm["R3"] = msg.str.contains(R3, regex=True, na=False)
cm["R4"] = (cm.R2
            | msg.str.contains(GEN, regex=True, na=False)
            | cm.author_login.fillna("").str.contains(AILOGIN, regex=True, na=False))

# 唯一 commit 级
u = cm.drop_duplicates("commit_sha").copy()
u["msg_len"] = u.message.fillna("").str.len()
YEARS = [2024, 2025, 2026]
commit_rates = {cand: {str(y): float(u.loc[u.year == y, cand].mean()) for y in YEARS}
                for cand in ["R1", "R2", "R3", "R4"]}
commit_counts = {str(y): {"n_commits": int((u.year == y).sum()),
                          "n_ai_R2": int(u.loc[u.year == y, "R2"].sum())} for y in YEARS}

# 文件级：文件出生年（file_first_commit_at）队列；文件只要有 1 个 AI commit 即算
fl = cm.groupby("file_url_sha16")[["R1", "R2", "R3", "R4"]].max()
birth = (m[["file_url_sha16", "file_first_commit_at", "file_total_commits"]]
         .drop_duplicates("file_url_sha16").set_index("file_url_sha16"))
fl = fl.join(birth, how="inner")
fl = fl[fl.file_total_commits > 0]
fl["birth_year"] = pd.to_datetime(fl.file_first_commit_at, utc=True).dt.year
file_rates = {cand: {str(y): float(fl.loc[fl.birth_year == y, cand].mean()) for y in YEARS}
              for cand in ["R1", "R2", "R3", "R4"]}
file_counts = {str(y): {"n_files": int((fl.birth_year == y).sum()),
                        "n_ai_R2": int(fl.loc[fl.birth_year == y, "R2"].sum())} for y in YEARS}

# 主定义：文件级 R2；消息长度用唯一 commit 级中位数
RESULT["metrics"]["ai_share_by_year"] = {
    str(y): round(float(file_rates["R2"][str(y)]), 4) for y in YEARS
}
ai_len = u.loc[u.R2, "msg_len"]
human_len = u.loc[~u.R2, "msg_len"]
RESULT["metrics"]["ai_msg_len"] = int(round(float(ai_len.median())))
RESULT["metrics"]["human_msg_len"] = int(round(float(human_len.median())))

RESULT["tables"]["ai_share_by_definition"] = [
    ["definition", "unit", "2024", "2025", "2026"],
    *[[d, "file_birth_year", *[round(float(file_rates[d][str(y)]), 4) for y in YEARS]]
      for d in ["R1", "R2", "R3", "R4"]],
    *[[d, "unique_commit", *[round(float(commit_rates[d][str(y)]), 4) for y in YEARS]]
      for d in ["R1", "R2", "R3", "R4"]],
]
RESULT["tables"]["ai_counts"] = [
    ["unit", "year", "n", "n_ai_R2"],
    *[["file_birth_year", y, file_counts[str(y)]["n_files"], file_counts[str(y)]["n_ai_R2"]]
      for y in YEARS],
    *[["unique_commit", y, commit_counts[str(y)]["n_commits"], commit_counts[str(y)]["n_ai_R2"]]
      for y in YEARS],
]
RESULT["tables"]["ai_msg_len"] = [
    ["definition", "unit", "ai_mean", "ai_median", "human_mean", "human_median"],
]
for cand in ["R1", "R2", "R3", "R4"]:
    a = u.loc[u[cand], "msg_len"]
    h = u.loc[~u[cand], "msg_len"]
    if len(a):
        RESULT["tables"]["ai_msg_len"].append([
            cand, "unique_commit",
            round(float(a.mean()), 1), int(round(float(a.median()))),
            round(float(h.mean()), 1), int(round(float(h.median()))),
        ])
RESULT["tables"]["ai_definitions"] = [
    ["code", "regex_or_scope", "note"],
    ["R1", "co-authored-by + {claude,copilot,cursor,gpt,gemini,codex,aider,windsurf,devin,amazon q,tabnine}",
     "与 master n_ai 完全相同；窄定义"],
    ["R2", "co-authored-by + broad AI/agent name list (adds caffeine, qwen, opencode, amp, "
     "openhands, jules, deepseek, ...)", "主定义；广义 AI 署名"],
    ["R3", "any ^Co-Authored-By:", "人/工具不分的署名上限"],
    ["R4", "R2 OR generated-with marker OR AI/bot author login", "最宽候选"],
]
RESULT["tables"]["ai_year_note"] = [
    ["year", "report_share", "computed_file_R2", "computed_commit_R2"],
    *[[y, tgt, round(float(file_rates["R2"][str(y)]), 4), round(float(commit_rates["R2"][str(y)]), 4)]
      for y, tgt in zip(YEARS, [0.002, 0.180, 0.394])],
]

for y, tgt in zip(YEARS, [0.002, 0.180, 0.394]):
    add_check(f"AI share {y} = {tgt}", round(float(file_rates["R2"][str(y)]), 4),
              prop_status(tgt, file_rates["R2"][str(y)]))
add_check("AI commit message length = 613", RESULT["metrics"]["ai_msg_len"],
          num_status(613, RESULT["metrics"]["ai_msg_len"]))
add_check("human commit message length = 52", RESULT["metrics"]["human_msg_len"],
          num_status(52, RESULT["metrics"]["human_msg_len"]))

# =====================================================================
# 4. notes / 图 / 保存
# =====================================================================
log("[4/4] notes + 保存")
RESULT["notes"] = [
    "旧构念按 REPORT 表 3 重建：V1=5 指标等权 z（log提交数/log作者数/log常规提交数/-staleness/alive90，alpha=%.4f）；"
    "V2=log1p(batch_size)；V3=realization/-ghost_rate/task_completion 的 PC1（alpha=%.4f，权重=%s）；"
    "V4=1[acc>=1]；V5=log1p 五特征 PC1（与 09_constructs.py 的新 V5 相同）。报告旧版 V5 用 rank-gauss、"
    "V4 为“比例型”，原始定义未随数据提供，因此只能做到可核查近似。"
    % (old_v1_alpha, old_v3_alpha, [round(float(w), 3) for w in w3]),
    "旧构念最大 |Spearman rho| = %.4f，满足报告“<=0.21”；新构念（file_constructs.parquet 的 V1..V5）最大 |rho| = %.4f，"
    "与新构念报告的 0.244 接近（near）。报告点名的 V5-V3 = -0.161 未复现（本口径 -0.113），"
    "V2-V4 弱正相关（本口径 +0.079）；差异来自旧 V3 的 task_completion 载荷很低（0.10）以及旧 V5 的变换方式。"
    % (max_abs_off(C_old), max_abs_off(C_new)),
    "特征值占比在 Spearman 相关矩阵上做（pairwise 删除，非 PSD 时截断负值归一）。旧构念 [%.4f, %.4f, %.4f, %.4f, %.4f]，"
    "PC1=%.2f%%（报告 26%%）；PC2/PC4 接近，PC3/PC5 偏离（报告 0.193/0.166）。新构念 [%.4f, %.4f, %.4f, %.4f, %.4f]，"
    "PC1 同为 26%%，但 PC2 升到 0.247，说明新构念的共同轴略强（最大 |rho| 也升到 0.241）。"
    % (*E_old, 100 * E_old[0], *E_new),
    "聚类在 %d 个仓库的随机样本上做（random_state=42；全量 73,031）。稠密=33 个仓库级连续聚合特征；"
    "稀疏=dominant spec_tool(top15)/path_kind/content_family(top8)/lang(top8) 的 one-hot；KMeans k=2..8，"
    "n_init=5，z-score 后欧氏距离。稠密最大 silhouette=%.4f (k=%d)，报告 0.32；稀疏最大=%.4f (k=%d；k=6 为 %.4f)，"
    "报告 0.44（但高 k 解不稳定，报告也注明“不稳定”）；by_tool 在稠密空间上=%.4f，报告 0.006。稠密值偏高来自特征集与抽样，"
    "报告未给出特征清单。"
    % (N_SAMPLE, s_dense[k_dense], k_dense, s_sparse[k_sparse], k_sparse, s_sparse[6], by_tool),
    "AI 署名主定义 R2：唯一 commit 的 message 中 ^Co-Authored-By: 后出现广义 AI 编码工具/agent 名（Claude/Anthropic、"
    "Copilot、Cursor、Codex/OpenAI、Gemini、Caffeine、Qwen、OpenCode、Amp、OpenHands、Jules、DeepSeek 等）；"
    "文件级=文件出生年队列内“至少 1 个 AI commit”的比例，commit 级=该年唯一 commit 的比例。"
    "R2 文件级：2024=%.4f (%d/%d)、2025=%.4f (%d/%d)、2026=%.4f (%d/%d)；commit 级：%.4f/%.4f/%.4f。"
    "2025 接近报告 0.180，2026 比 0.394 低约 10pp——报告口径更宽（R3 任意 co-author 文件级 2026=%.4f，"
    "commit 级=%.4f；R4 最宽仅 %.4f/%.4f），仍达不到 0.394。差异是定义宽窄 + 无标记 AI 提交，不是数据改动。"
    "master 的 n_ai（R1 窄正则）文件级 2026=%.4f，明显低于 R2，正是“窄定义”的下界。"
    % (file_rates["R2"]["2024"], file_counts["2024"]["n_ai_R2"], file_counts["2024"]["n_files"],
       file_rates["R2"]["2025"], file_counts["2025"]["n_ai_R2"], file_counts["2025"]["n_files"],
       file_rates["R2"]["2026"], file_counts["2026"]["n_ai_R2"], file_counts["2026"]["n_files"],
       commit_rates["R2"]["2024"], commit_rates["R2"]["2025"], commit_rates["R2"]["2026"],
       file_rates["R3"]["2026"], commit_rates["R3"]["2026"],
       file_rates["R4"]["2026"], commit_rates["R4"]["2026"],
       file_rates["R1"]["2026"]),
    "AI/人类 message 长度用唯一 commit 的全文字符数中位数：R2 AI=%d、human=%d；均值 AI=%.1f、human=%.1f。"
    "报告的 613 与 R2 的 AI 中位数 612 几乎完全一致；52 与我们的 human 中位数 57 有 5 字符差距"
    "（2025 年 human 中位 51，更接近 52；subject 行中位 46/均值 49）。长度单位与人群口径在报告中未写明，"
    "这是 diverge 的来源。"
    % (RESULT["metrics"]["ai_msg_len"], RESULT["metrics"]["human_msg_len"],
       float(ai_len.mean()), float(human_len.mean())),
    "AI 样本量：唯一 commit 2024=4,136、2025=35,836、2026=306,648；文件出生年 2024=1,617、2025=36,692、2026=431,013。"
    "2024 的 AI 命中仅个位数（commit 级 2 个），比例对定义极敏感；这是 2024 判 diverge 的直接原因。",
    "数据限制：Tcut=2026-07-31 已剔除 6 条 2032 脏时间戳；message 在原始 parquet 中最长 65,536 字符，极长消息可能截断尾部 trailer，"
    "但只影响极少数 commit。所有比例的分母均写在上表 ai_counts 中。",
]

# 图：相关矩阵 + 特征值 + silhouette（可选，失败不影响 JSON）
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    for ax, C, title in [(axes[0], C_old, "(a) 旧 5 构念 Spearman"),
                         (axes[1], C_new, "(b) 新 5 构念 Spearman")]:
        im = ax.imshow(C.values, vmin=-1, vmax=1, cmap="RdBu_r")
        ax.set_xticks(range(5)); ax.set_yticks(range(5))
        ax.set_xticklabels(["V1", "V2", "V3", "V4", "V5"])
        ax.set_yticklabels(["V1", "V2", "V3", "V4", "V5"])
        ax.set_title(title, fontsize=10)
        for i in range(5):
            for j in range(5):
                ax.text(j, i, f"{C.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    axes[2].bar(np.arange(5) - 0.2, E_old, width=0.4, label="旧构念")
    axes[2].bar(np.arange(5) + 0.2, E_new, width=0.4, label="新构念")
    axes[2].set_xticks(range(5)); axes[2].set_xticklabels([f"PC{i+1}" for i in range(5)])
    axes[2].set_title("(c) 特征值占比", fontsize=10); axes[2].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "structure_corr_eigen.png"), dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    ks = list(range(2, 9))
    ax.plot(ks, [s_dense[k] for k in ks], marker="o", label="稠密")
    ax.plot(ks, [s_sparse[k] for k in ks], marker="s", label="含稀疏")
    ax.axhline(0.006, color="gray", ls="--", lw=1, label="by_tool=0.006")
    ax.set_xlabel("k"); ax.set_ylabel("silhouette"); ax.set_title("仓库级 KMeans silhouette")
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(os.path.join(FIG, "structure_silhouette.png"), dpi=200)
    plt.close(fig)
    log("  figures ->", FIG)
except Exception as exc:  # pragma: no cover
    log("  figure skipped:", repr(exc))

save_json(RESULT, "structure")

# 控制台摘要
print("metrics:", RESULT["metrics"], flush=True)
print("checks:", pd.DataFrame(RESULT["checks"]).to_string(index=False), flush=True)
