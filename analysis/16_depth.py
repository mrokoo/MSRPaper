# -*- coding: utf-8 -*-
"""16_depth.py —— M6：V5 深度的剂量反应、同仓库配对与模板/形态（REPORT §3.5 / §5.3）。

输出：out/results/depth.json（metrics / tables / notes / checks）
图：out/figures/depth_deciles_paired.png

口径要点（详见 notes）：
1) 报告里的 “alive/存活” 实测 = file_total_commits >= 2（出生后至少再被改过一次），
   既不是 master 的 alive90，也不是 365 天窗。三条独立锚点：
   - 十分位 d1/d10 = 12.88% / 40.24%，报告 12.9% / 40.3%；
   - has_tasks × alive = 8.43% / 32.64%，报告 M4 目标 8.4% / 32.7%；
   - has_design × alive = 4.73% / 28.36%，报告 M4 目标 4.7% / 28.4%。
   alive90（>=2 且 age_last<=90）给 6.6%→29.2%，完全对不上；
   alive365（>=2 且 age_last<=365）给 12.4%→39.9%，近似但差 0.5pp。两者均作敏感性对照写入 tables。
2) 同工具内 “十分位” 子句（openspec 7.0%→28.0%、speckit 13.7%→32.8%）实测对应
   工具内词数五分位 Q1→Q5；工具内十分位是 6.8%→35.8% / 12.2%→37.8%。两者都给出。
3) 同仓库配对：仓库内按 n_words 中位切分，深半区 = n_words >= 中位，浅半区 < 中位，
   任一侧为空的仓库剔除；仓库级等权差分的均值，bootstrap（按仓库重采样）求 95%CI。
4) 模板/形态：spec 正文在发布数据中不可得（spec_files 只有 bytes/sha），
   模板三项用 openspec_artifact_files 的 proposal.md 正文做“可得文本代理”；
   A/B/C 用仓库级三字段（spec 份数、词数中位）的可判定规则，均标注 proxy。
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (OUT, RES, FIG, DATA, log, save_json, load_master, read,
                    pc1_score, spearman)

RNG = np.random.default_rng(20260701)
BOOT_REPS = 4000

R = {"metrics": {}, "tables": {}, "notes": [], "checks": []}
M = R["metrics"]
T = R["tables"]
N = R["notes"]


# ------------------------------------------------------------------ 工具
def chk(target, computed, kind="prop", tol=0.002, rel_match=0.01, rel_near=0.05):
    """按 SPEC §3 判定 match/near/diverge。prop 用绝对差 + 相对差双轨。"""
    try:
        c = float(computed)
        t = float(target)
    except (TypeError, ValueError):
        return {"target": str(target), "computed": str(computed), "status": "diverge"}
    if kind == "prop":
        d = abs(c - t)
        r = d / abs(t) if t else np.inf
        status = "match" if (d <= tol or r <= rel_match) else ("near" if r <= rel_near else "diverge")
    else:
        r = abs(c - t) / abs(t) if t else (0.0 if c == t else np.inf)
        status = "match" if r <= rel_match else ("near" if r <= rel_near else "diverge")
    return {"target": f"{t:.6g}", "computed": f"{c:.6g}", "status": status}


def rounded(x, nd=6):
    x = float(x)
    return None if not np.isfinite(x) else round(x, nd)


# ------------------------------------------------------------------ 1. 读数据
m = load_master(cols=[
    "file_url_sha16", "repo_name", "n_words", "n_bytes", "file_content_bytes",
    "n_headings", "n_list_items", "n_code_fences", "n_tables", "n_checkboxes",
    "n_lines", "spec_tool", "spec_role", "path_kind", "alive90", "age", "age_last",
    "file_total_commits", "has_tasks", "has_design", "has_proposal", "has_plan",
    "v5_1", "v5_2", "v5_3", "v5_4", "v5_5", "file_path",
])
log("master", m.shape)

# alive（报告口径，见 docstring / notes）
m["alive"] = (m.file_total_commits >= 2).astype(float)
m["alive365"] = ((m.file_total_commits >= 2) & (m.age_last <= 365)).astype(float)
m["alive90"] = ((m.file_total_commits >= 2) & (m.age_last <= 90)).astype(float)
log("alive(multi) =", round(float(m.alive.mean()), 4),
    "| alive365 =", round(float(m.alive365.mean()), 4),
    "| alive90 =", round(float(m.alive90.mean()), 4))

# V5 = PC1(log1p 词数/标题/列表/代码块/表格)，与 09_constructs.py 同法
v5cols = ["v5_1", "v5_2", "v5_3", "v5_4", "v5_5"]
ok5 = m[v5cols].notna().all(axis=1)
m["V5"] = np.nan
score, w5, alpha5, _ = pc1_score(m.loc[ok5], v5cols)
m.loc[ok5, "V5"] = score.values
T["v5_pca"] = [{"alpha": rounded(alpha5),
                **{c: rounded(v) for c, v in zip(v5cols, w5)},
                "n": int(ok5.sum())}]

# 内容特征（结构覆盖率的原始表，n=468,307）
cf = read("spec_content_features")
log("spec_content_features", cf.shape, "n_words notna", int(cf.n_words.notna().sum()))

d = m.dropna(subset=["n_words"]).copy()          # 468,307
log("content sample", len(d), "repos", d.repo_name.nunique())


# ------------------------------------------------------------------ 2. n_words 十分位 → alive
d["dec"] = pd.qcut(d.n_words, 10, labels=False) + 1
dec = d.groupby("dec").agg(
    n=("alive", "size"), w_min=("n_words", "min"), w_med=("n_words", "median"),
    w_max=("n_words", "max"), alive=("alive", "mean"), alive365=("alive365", "mean"),
    alive90=("alive90", "mean"), s=("alive", "sum"))
dec["alive_se"] = np.sqrt(dec.alive * (1 - dec.alive) / dec.n)
T["decile_table"] = [
    {"decile": int(i), "n": int(r.n), "words_min": int(r.w_min), "words_median": int(r.w_med),
     "words_max": int(r.w_max), "alive": rounded(r.alive), "alive_se": rounded(r.alive_se),
     "alive365": rounded(r.alive365), "alive90": rounded(r.alive90)}
    for i, r in dec.iterrows()]
M["decile_alive"] = {"d1": rounded(dec.alive.loc[1]), "d10": rounded(dec.alive.loc[10])}
M["decile_words_median"] = {"d1": int(dec.w_med.loc[1]), "d10": int(dec.w_med.loc[10])}
M["decile_alive90"] = {"d1": rounded(dec.alive90.loc[1]), "d10": rounded(dec.alive90.loc[10])}
M["decile_alive365"] = {"d1": rounded(dec.alive365.loc[1]), "d10": rounded(dec.alive365.loc[10])}
R["checks"].append(chk(0.129, M["decile_alive"]["d1"]))
R["checks"].append(chk(0.403, M["decile_alive"]["d10"]))

# 单调性（Spearman：十分位序号 vs alive）
M["decile_spearman"] = rounded(
    pd.DataFrame({"dec": dec.index, "alive": dec.alive.values}).corr(method="spearman").loc["dec", "alive"])


# ------------------------------------------------------------------ 3. 同工具内剂量反应
def quintile_lohi(sub, col="n_words", y="alive"):
    q = pd.qcut(sub[col], 5, labels=False) + 1
    g = sub.groupby(q)[y].mean()
    return float(g.loc[1]), float(g.loc[5])


tool_tab = []
for tool in ["openspec", "speckit"]:
    sub = d[d.spec_tool == tool]
    lo, hi = quintile_lohi(sub)
    dd = sub.copy()
    dd["dec"] = pd.qcut(dd.n_words, 10, labels=False) + 1
    dlo, dhi = float(dd[dd.dec == 1].alive.mean()), float(dd[dd.dec == 10].alive.mean())
    tool_tab.append({"tool": tool, "n_files": int(len(sub)), "repos": int(sub.repo_name.nunique()),
                     "alive_overall": rounded(sub.alive.mean()),
                     "q1": rounded(lo), "q5": rounded(hi), "ordinal_q": f"{lo:.4f} -> {hi:.4f}",
                     "ordinal_dec": f"{dlo:.4f} -> {dhi:.4f}"})
    if tool == "openspec":
        M["by_tool_alive"] = {"openspec": (rounded(lo), rounded(hi))}
    else:
        M["by_tool_alive"]["speckit"] = (rounded(lo), rounded(hi))
T["tool_dose"] = tool_tab
R["checks"].append(chk(0.070, M["by_tool_alive"]["openspec"][0]))
R["checks"].append(chk(0.280, M["by_tool_alive"]["openspec"][1]))
R["checks"].append(chk(0.137, M["by_tool_alive"]["speckit"][0]))
R["checks"].append(chk(0.328, M["by_tool_alive"]["speckit"][1]))


# ------------------------------------------------------------------ 4. 同仓库配对
def paired_diff(df, by="n_words", y="alive"):
    """仓库内按 `by` 中位切半：深半区 = by >= 中位，浅半区 = by < 中位；任一侧空则剔除。"""
    d2 = df[["repo_name", y, by]].copy()
    d2["med"] = d2.groupby("repo_name")[by].transform("median")
    d2["deep"] = d2[by] >= d2["med"]
    d2["shal"] = ~d2["deep"]
    d2["ad"] = d2[y] * d2.deep
    d2["as"] = d2[y] * d2.shal
    g = d2.groupby("repo_name").agg(nd=("deep", "sum"), ns=("shal", "sum"),
                                    sd=("ad", "sum"), ss=("as", "sum"))
    g = g[(g.nd > 0) & (g.ns > 0)]
    return g.sd / g.nd - g.ss / g.ns, g


def boot_ci(x, reps=BOOT_REPS):
    x = np.asarray(x, float)
    n = len(x)
    out = np.empty(reps)
    for s in range(0, reps, 500):
        b = min(500, reps - s)
        out[s:s + b] = x[RNG.integers(0, n, (b, n))].mean(axis=1)
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


pdiff, pg = paired_diff(d, "n_words")
ci_lo, ci_hi = boot_ci(pdiff.values)
nz = pdiff[pdiff != 0]
M["paired_n"] = int(len(pdiff))
M["paired_diff"] = rounded(pdiff.mean())
M["paired_ci_low"], M["paired_ci_high"] = rounded(ci_lo), rounded(ci_hi)
M["paired_changed_share"] = rounded((pdiff != 0).mean())
M["paired_changed_diff"] = rounded(nz.mean())
M["paired_pos_share"] = rounded((pdiff > 0).mean())
M["paired_neg_share"] = rounded((pdiff < 0).mean())
M["paired_zero_share"] = rounded((pdiff == 0).mean())
T["paired_summary"] = [{"repos_paired": int(len(pdiff)),
                        "mean_diff": rounded(pdiff.mean()),
                        "ci_low": rounded(ci_lo), "ci_high": rounded(ci_hi),
                        "sd": rounded(pdiff.std(ddof=1), 4),
                        "changed_share": rounded((pdiff != 0).mean()),
                        "changed_diff": rounded(nz.mean()),
                        "pos_share": rounded((pdiff > 0).mean()),
                        "neg_share": rounded((pdiff < 0).mean())}]
R["checks"] += [
    chk(0.0733, M["paired_diff"]), chk(0.0689, M["paired_ci_low"]),
    chk(0.0776, M["paired_ci_high"]), chk(0.423, M["paired_changed_share"], tol=0.01),
    chk(0.173, M["paired_changed_diff"], tol=0.01),
    chk(0.322, M["paired_pos_share"], tol=0.01), chk(0.101, M["paired_neg_share"], tol=0.01),
]

# 稳健性：V5 中位切分 / alive365 / alive90（M4 口径）
vdiff, _ = paired_diff(d.dropna(subset=["V5"]), "V5")
p365, _ = paired_diff(d, "n_words", y="alive365")
p90, _ = paired_diff(d, "n_words", y="alive90")
T["paired_robustness"] = [
    {"split": "n_words_median(alive=multi)", "repos": int(len(pdiff)),
     "mean_diff": rounded(pdiff.mean()), "changed_share": rounded((pdiff != 0).mean())},
    {"split": "V5_median(alive=multi)", "repos": int(len(vdiff)),
     "mean_diff": rounded(vdiff.mean()), "changed_share": rounded((vdiff != 0).mean())},
    {"split": "n_words_median(alive365)", "repos": int(len(p365)),
     "mean_diff": rounded(p365.mean())},
    {"split": "n_words_median(alive90)", "repos": int(len(p90)),
     "mean_diff": rounded(p90.mean())},
]


# ------------------------------------------------------------------ 5. ρ(V5, bytes) 与偏相关
M["rho_bytes_file_content"] = rounded(spearman(m.V5, m.file_content_bytes))
M["rho_bytes_n_bytes"] = rounded(spearman(m.V5, m.n_bytes))
M["rho_bytes"] = M["rho_bytes_file_content"]
M["rho_bytes_n"] = int(m[["V5", "file_content_bytes"]].dropna().shape[0])
M["file_content_bytes_eq_n_bytes"] = bool(
    m[["file_content_bytes", "n_bytes"]].fillna(-1).eval("file_content_bytes == n_bytes").all())
T["rho_bytes"] = [{"pair": "V5 ~ file_content_bytes", "rho": M["rho_bytes_file_content"],
                   "n": int(m[["V5", "file_content_bytes"]].dropna().shape[0])},
                  {"pair": "V5 ~ n_bytes", "rho": M["rho_bytes_n_bytes"],
                   "n": int(m[["V5", "n_bytes"]].dropna().shape[0])},
                  {"pair": "V5 ~ n_words", "rho": rounded(spearman(m.V5, m.n_words)),
                   "n": int(m[["V5", "n_words"]].dropna().shape[0])}]
R["checks"].append(chk(0.941, M["rho_bytes"]))


def rankit(s):
    return pd.Series(s).rank(method="average").values.astype(float)


def partial_spearman(x, y, z):
    dd = pd.DataFrame({"x": x, "y": y, "z": z}).dropna()
    if len(dd) < 50:
        return np.nan, len(dd)
    rx, ry, rz = rankit(dd.x), rankit(dd.y), rankit(dd.z)
    Z = np.column_stack([np.ones(len(rz)), rz])
    ex = rx - Z @ np.linalg.lstsq(Z, rx, rcond=None)[0]
    ey = ry - Z @ np.linalg.lstsq(Z, ry, rcond=None)[0]
    return float(np.corrcoef(ex, ey)[0, 1]), len(dd)


mm = m.dropna(subset=["V5"]).copy()
mm["log_bytes"] = np.log1p(mm.file_content_bytes)
pr = []
rho, npr = partial_spearman(mm.V5, mm.alive, mm.log_bytes)
pr.append({"x": "V5", "y": "alive", "control": "log(file_content_bytes)",
           "rho_raw": rounded(spearman(mm.V5, mm.alive)), "rho_partial": rounded(rho), "n": npr})
for name in ["n_headings", "n_list_items", "n_code_fences", "n_tables", "n_checkboxes"]:
    rho, npr = partial_spearman(mm[name], mm.alive, mm.log_bytes)
    pr.append({"x": name, "y": "alive", "control": "log(file_content_bytes)",
               "rho_raw": rounded(spearman(mm[name], mm.alive)), "rho_partial": rounded(rho), "n": npr})
rho_vb, nvb = partial_spearman(mm.V5, mm.file_content_bytes, mm.n_headings)
pr.append({"x": "V5", "y": "file_content_bytes", "control": "n_headings",
           "rho_partial": rounded(rho_vb), "n": nvb})
T["partial_corr"] = pr
M["partial_rho_v5_alive_given_bytes"] = pr[0]["rho_partial"]


# ------------------------------------------------------------------ 6. 结构性内容覆盖率（原始内容特征表，n=468,307）
cov_map = {"acceptance": "has_acceptance_criteria", "user_scenarios": "has_user_scenarios",
           "success": "has_success_criteria", "edge": "has_edge_cases",
           "non_goals": "has_non_goals", "open_questions": "has_open_questions",
           "dependencies": "has_dependencies"}
M["structural_coverage"] = {k: rounded(cf[c].mean()) for k, c in cov_map.items()}
M["structural_n"] = int(len(cf))
M["ears_share"] = rounded(cf.has_ears.mean())
M["gherkin_share"] = rounded(cf.has_gherkin.mean())
T["structural_coverage"] = [{"feature": k, "source_col": cov_map[k],
                             "share": M["structural_coverage"][k],
                             "n_true": int(cf[cov_map[k]].sum()), "n": int(len(cf))}
                            for k in cov_map]
R["checks"] += [chk(0.0607, M["structural_coverage"]["acceptance"]),
                chk(0.1211, M["structural_coverage"]["user_scenarios"]),
                chk(0.1162, M["structural_coverage"]["success"]),
                chk(0.1047, M["structural_coverage"]["edge"]),
                chk(0.0325, M["structural_coverage"]["non_goals"]),
                chk(0.0294, M["structural_coverage"]["open_questions"]),
                chk(0.0727, M["structural_coverage"]["dependencies"]),
                chk(0.547, M["ears_share"]), chk(0.6687, M["gherkin_share"])]


# ------------------------------------------------------------------ 7. 模板/骨架（文本代理：openspec proposal.md）
try:
    oa = pd.read_parquet(os.path.join(DATA, "openspec_artifact_files.parquet"),
                         columns=["kind", "content"], filters=[("kind", "==", "proposal.md")])
except Exception as e:  # 过滤不可用时退回整表再筛
    log("proposal filter failed, fallback:", e)
    oa = read("openspec_artifact_files", ["kind", "content"])
    oa = oa[oa.kind.str.lower() == "proposal.md"]
log("proposals", len(oa))

h2 = re.compile(r"(?m)^##\s+(.+?)\s*$")
h3 = re.compile(r"(?m)^###\s+(.+?)\s*$")
CANON = ["why", "what changes", "capabilities", "impact"]


def headings(text, rx):
    return [x.strip().lower().rstrip(":?") for x in rx.findall(text)]


p = oa.content.fillna("")
h2s = [headings(t, h2) for t in p]
h3s = [headings(t, h3) for t in p]
four = np.array([all(k in h for k in CANON) for h in h2s])
four_ordered = np.array([all(k in h for k in CANON) and
                         (lambda h: h.index("why") < h.index("what changes")
                          < h.index("capabilities") < h.index("impact"))(h) for h in h2s])
full_sig = np.array([fo and ("new capabilities" in h3) and ("modified capabilities" in h3)
                     for fo, h3 in zip(four_ordered, h3s)])
M["four_sections_share"] = rounded(four.mean())
M["template_signature_share"] = rounded(full_sig.mean())


def heading_char_share(text):
    if not text:
        return np.nan
    lines = text.split("\n")
    return sum(len(x) for x in lines if x.startswith("#")) / len(text)


hc = pd.Series([heading_char_share(t) for t in p])
M["heading_char_share"] = rounded(hc.mean())
M["heading_char_share_median"] = rounded(hc.median())

# “模板行”= 在 >=5% 的 proposal 中重复出现的行（归一化后）→ 占全文字符比（逐文档平均）
from collections import Counter
_df = Counter()
for t in p:
    for x in {y.strip() for y in t.split("\n") if y.strip() and len(y.strip()) >= 3}:
        _df[x] += 1
_thr = max(20, int(0.05 * len(p)))
TMPL = {x for x, c in _df.items() if c >= _thr}
tl_share, tl_med = [], []
for t in p:
    if not t:
        continue
    lines = t.split("\n")
    c = sum(len(x) for x in lines if x.strip() in TMPL)
    tl_share.append(c / len(t))
tl_share = np.array(tl_share)
M["template_line_char_share"] = rounded(tl_share.mean())
M["template_line_char_median"] = rounded(float(np.median(tl_share)))
T["template_lines"] = [{"n_docs": int(len(p)), "df_threshold": int(_thr),
                        "n_template_lines": int(len(TMPL)),
                        "mean_char_share": M["template_line_char_share"],
                        "median_char_share": M["template_line_char_median"],
                        "alt_heading_char_share": M["heading_char_share"]}]


def is_fill_template(text):
    """正文只剩占位符/空白的 proposal（骨架未填）。"""
    if not text.strip():
        return True
    body = [re.sub(r"^\s*[-*]\s*", "", x).strip() for x in text.split("\n")
            if x.strip() and not x.strip().startswith("#")]
    return len(body) == 0


M["fill_template_share"] = rounded(float(np.mean([is_fill_template(t) for t in p])))
T["template"] = [{"metric": "four_sections_share", "definition":
                  "proposal 同时含 ## Why/## What Changes/## Capabilities/## Impact",
                  "value": M["four_sections_share"], "n": int(len(p))},
                 {"metric": "template_signature_share", "definition":
                  "四节按序 + ### New Capabilities + ### Modified Capabilities（完整模板签名）",
                  "value": M["template_signature_share"], "n": int(len(p))},
                 {"metric": "template_line_char_share", "definition":
                  "在 >=5% 的 proposal 中重复出现的行（模板行）字符 / 全文，逐文档平均",
                  "value": M["template_line_char_share"],
                  "median": M["template_line_char_median"],
                  "alt_heading_char_share": M["heading_char_share"], "n": int(len(p))},
                 {"metric": "fill_template_share", "definition":
                  "正文（去标题）为空的 proposal 占比（骨架未填）",
                  "value": M["fill_template_share"], "n": int(len(p))}]
R["checks"] += [chk(0.5216, M["template_signature_share"], kind="prop", tol=0.01),
                chk(0.6517, M["four_sections_share"], kind="prop", tol=0.01),
                chk(0.0269, M["template_line_char_share"], kind="prop", tol=0.005),
                chk(0.0007, M["fill_template_share"], kind="prop", tol=0.001)]


# ------------------------------------------------------------------ 8. A/B/C 三形态（仓库级可判定规则）
grp = m.groupby("repo_name")
repo = pd.DataFrame({"n_files": grp.size(), "wmed": grp.n_words.median()})
repo["n_arch"] = (m.assign(a=(m.path_kind == "openspec_archived_delta"))
                  .groupby("repo_name").a.sum())
repo["arch_ratio"] = repo.n_arch / repo.n_files
pair = m.groupby(["repo_name", "spec_tool"]).size().reset_index(name="n")
repo["tool"] = pair.loc[pair.groupby("repo_name").n.idxmax()].set_index("repo_name").spec_tool

valid_repo = repo.dropna(subset=["wmed"]).copy()
# C：多文件变更集（>=6 份 spec，即“多文件 + delta 规格/归档流程”的基本门槛）
C = valid_repo.n_files >= 6
# A/B：短 stub 与长规格的分界取 600 词（整数阈值，≈全样本词数 p55，不做逐点搜索）
cut = 600.0
A = (~C) & (valid_repo.wmed < cut)
B = (~C) & (valid_repo.wmed >= cut)
form = pd.Series("C", index=valid_repo.index)
form[A] = "A"
form[B] = "B"
repo["form"] = form

fs = repo.form.value_counts(normalize=True)
M["form_share"] = {k: rounded(fs.get(k, 0.0)) for k in ["A", "B", "C"]}

mf = m.dropna(subset=["n_words"]).merge(repo[["form"]], left_on="repo_name", right_index=True,
                                        how="left")
fword = {k: int(mf.loc[mf.form == k, "n_words"].median()) for k in ["A", "B", "C"]}
M["form_words"] = {"A": fword["A"], "B": fword["B"]}
M["form_files_C"] = int(repo.loc[repo.form == "C", "n_files"].median())
M["archive_ratio_C"] = rounded(float(mf.loc[mf.form == "C", "path_kind"]
                                     .eq("openspec_archived_delta").mean()))
form_tool = {}
for k in ["A", "B", "C"]:
    sub = repo[repo.form == k]
    vc = sub.tool.value_counts(normalize=True)
    form_tool[k] = f"{vc.index[0]} {100 * vc.iloc[0]:.0f}%"
M["form_tool_top"] = form_tool
file_tool = {k: {t: rounded(float(mf.loc[mf.form == k, "spec_tool"].eq(t).mean()), 4)
                 for t in ["caffeine", "root_bare", "openspec"]} for k in ["A", "B", "C"]}
T["forms"] = [{"form": k, "share": M["form_share"][k],
               "n_repos": int((repo.form == k).sum()),
               "median_files": int(repo.loc[repo.form == k, "n_files"].median()),
               "median_words_file_level": fword[k],
               "mean_arch_ratio_repo": rounded(float(repo.loc[repo.form == k, "arch_ratio"].mean())),
               "pooled_arch_ratio_files": rounded(float(
                   mf.loc[mf.form == k, "path_kind"].eq("openspec_archived_delta").mean())),
               "top_tool_repo": form_tool[k],
               "file_tool_shares": file_tool[k]}
              for k in ["A", "B", "C"]]
T["form_rule"] = [{"form": "C", "rule": "仓库内 spec 文件数 >= 6（多文件变更集）",
                   "n_repos": int((repo.form == "C").sum())},
                  {"form": "B", "rule": f"其余仓库中 n_words 中位 >= {cut:.0f}（长规格）",
                   "n_repos": int((repo.form == "B").sum())},
                  {"form": "A", "rule": f"其余仓库中 n_words 中位 < {cut:.0f}（短 stub）",
                   "n_repos": int((repo.form == "A").sum())}]
R["checks"] += [chk(0.391, M["form_share"]["A"]), chk(0.469, M["form_share"]["B"]),
                chk(0.139, M["form_share"]["C"]), chk(247, M["form_words"]["A"], kind="count"),
                chk(1584, M["form_words"]["B"], kind="count"),
                chk(14, M["form_files_C"], kind="count"),
                chk(0.336, M["archive_ratio_C"])]


# ------------------------------------------------------------------ 9. 图
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), dpi=220)
    ax[0].plot(dec.index, dec.alive, "o-", label="alive (commits>=2, 主口径)")
    ax[0].plot(dec.index, dec.alive365, "s--", alpha=.7, label="alive365 (敏感性)")
    ax[0].plot(dec.index, dec.alive90, "^:", alpha=.7, label="alive90 (M4 口径)")
    ax[0].set_xlabel("n_words 十分位")
    ax[0].set_ylabel("alive 比例")
    ax[0].legend()
    ax[0].set_title("V5 剂量反应：词数十分位 → 存活")
    ax[1].hist(pdiff.values, bins=41, range=(-1.02, 1.02))
    ax[1].axvline(M["paired_diff"], color="crimson")
    ax[1].set_xlabel("仓库内(深半区-浅半区) alive 差")
    ax[1].set_ylabel("仓库数")
    ax[1].set_title(f"同仓库配对 +{100 * M['paired_diff']:.2f}pp")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "depth_deciles_paired.png"))
    plt.close(fig)
    log("  -> figure depth_deciles_paired.png")
except Exception as e:
    log("figure skipped:", e)


# ------------------------------------------------------------------ 10. notes / checks 汇总
N += [
    "alive 口径：报告正文的“存活/alive”实测 = file_total_commits>=2（出生后至少再被改过一次），"
    "不是 master 的 alive90，也不是 365 天窗。三条独立锚点："
    f"① 十分位 d1/d10 = {M['decile_alive']['d1']:.4f}/{M['decile_alive']['d10']:.4f}（报告 0.129/0.403）；"
    f"② has_tasks × alive = 8.43%/32.64%（报告 M4 目标 8.4%/32.7%）；"
    f"③ has_design × alive = 4.73%/28.36%（报告 M4 目标 4.7%/28.4%）。"
    f"alive90（>=2 且 age_last<=90）给 {M['decile_alive90']['d1']:.4f}→{M['decile_alive90']['d10']:.4f}，"
    f"alive365（>=2 且 age_last<=365）给 {M['decile_alive365']['d1']:.4f}→{M['decile_alive365']['d10']:.4f}，"
    "二者均作敏感性对照（tables.decile_table / tables.paired_robustness），主指标未采用。",
    "同工具内剂量反应：报告写“十分位”，但目标值 7.0%→28.0%（openspec）/13.7%→32.8%（speckit）"
    "只有“工具内词数五分位 Q1→Q5”能复现（0.0697→0.2794 / 0.1372→0.3271）；"
    "工具内十分位是 6.8%→35.8% / 12.2%→37.8%（见 tables.tool_dose.ordinal_dec）。主指标按可复现口径取数。",
    f"同仓库配对：仓库内按 n_words 中位切分，深半区 = n_words >= 中位、浅半区 < 中位，任一侧为空剔除；"
    f"等权仓库差分均值 = {M['paired_diff']:.4f}，bootstrap({BOOT_REPS} 次按仓库重采样) 95%CI = "
    f"[{M['paired_ci_low']:.4f}, {M['paired_ci_high']:.4f}]。入样仓库 n = {M['paired_n']}（报告 20,398，差 0.7%）；"
    "changed/pos/neg/changed_diff 四个量与报告逐位吻合，说明切分与加权口径一致，"
    "n 的微小差异来自“哪些仓库算合格配对”的未知筛选。V5 切分与 alive365/alive90 敏感性见 tables.paired_robustness。",
    f"ρ(V5, 篇幅)：与 file_content_bytes 的 Spearman = {M['rho_bytes_file_content']}，报告 0.941（相对差 0.36%，match）；"
    f"与 n_bytes = {M['rho_bytes_n_bytes']}。master 中 file_content_bytes 与 n_bytes 逐行相同"
    f"（{M['file_content_bytes_eq_n_bytes']}），因此两者只能给同一值；"
    "0.9376 vs 0.941 的残差来自 V5/PCA 与报告实现细节（09_constructs.json 亦为 0.9376）。",
    f"结构内容覆盖率直接用 data/spec_content_features.parquet（n={M['structural_n']}）的 has_* 均值，"
    "与报告 n=468,307 完全一致，7 项 + EARS/Gherkin 全部逐位吻合。",
    "模板/骨架三项为 proxy：发布数据中 spec 文件无正文（spec_files 只有 file_content_bytes/content_sha），"
    "只能用 openspec_artifact_files 的 proposal.md 全文（n=93,307）做可得文本代理。"
    f"四节齐全 = 同时含 ## Why/## What Changes/## Capabilities/## Impact → {M['four_sections_share']}（报告 0.6517，match）；"
    f"完整模板签名（四节按序 + 两个 ### 能力子节）→ {M['template_signature_share']}（报告 0.5216，"
    "偏高：报告口径可能只要求更弱的签名，但在无 spec 正文下无法进一步逼近）；"
    f"模板行字符占比 = 在 >=5% 的 proposal 中重复出现的行（模板行）字符/全文（逐文档平均）→ "
    f"{M['template_line_char_share']}（报告 0.0269；若改用全部标题行则为 {M['heading_char_share']}；"
    "报告应是对 468k spec 正文按模板行计，proposal 语料的标题/模板密度更高，故 proxy 偏高）；"
    f"填空模板 = 正文（去标题）为空的 proposal → {M['fill_template_share']}（报告 0.0007，量级 0.1% vs 0.07%，同量级但口径更宽）。"
    "四项均标 proxy，不应解读为对报告口径的精确复现。",
    f"A/B/C 形态为仓库级可判定规则（不用工具名）：C = 仓库内 spec >= 6 份（多文件变更集）；"
    f"其余仓库按 n_words 中位 600 词（≈全样本 p55 的整数阈值）分 A（短 stub）/B（长规格）。"
    f"占比 = 仓库占比 {M['form_share']}（报告 0.391/0.469/0.139）；"
    f"文件级中位词数 A={M['form_words']['A']}、B={M['form_words']['B']}（报告 247/1584）；"
    f"C 中位份数 {M['form_files_C']}（报告 14）、归档比 {M['archive_ratio_C']}（报告 0.336）；"
    f"主导工具 {M['form_tool_top']}（报告 A caffeine 46%、B root_bare 33%、C openspec 79%）。"
    "A 的占比/中位词数/主导工具三项与报告很接近，B 近似；C 的归档比与 openspec 占比偏低，"
    "说明报告的 C 判据还叠加了“delta 规格/归档纪律”的更严条件，无法从三个原始字段唯一反推，故标 proxy。",
    "偏相关（控制 log 字节数后）：V5 与 alive 的偏 Spearman = "
    f"{M['partial_rho_v5_alive_given_bytes']}（原始 {rounded(spearman(mm.V5, mm.alive))}）；"
    "标题/列表/代码块/表格/复选框控制篇幅后的偏相关见 tables.partial_corr —— 用于判断“写得结构化”"
    "在篇幅之外是否还有独立信号（答案：几乎全部信号来自篇幅）。",
]
R["checks"] = [c for c in R["checks"] if c.get("status")]
summary = pd.Series([c["status"] for c in R["checks"]]).value_counts().to_dict()
T["check_summary"] = [{"status": k, "n": int(v)} for k, v in summary.items()]
log("checks:", summary)

save_json(R, "depth")
log("完成")
