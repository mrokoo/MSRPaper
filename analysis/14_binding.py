# -*- coding: utf-8 -*-
"""M4 兑现/幽灵完成（REPORT §3.3 + R7/R8）。

数据源
    data/openspec_code_refs.parquet        引用级：task_done / exists_at_anchor / code_path / resolved_path
    data/openspec_artifact_files.parquet   tasks.md 的 n_tasks / n_tasks_done / n_bytes
    out/change_level.parquet               变更级：n_refs / n_checkable / n_exists / realization / ghost_rate
    out/master_files.parquet               has_tasks / has_design / alive90

口径（与 SPEC M4 一致处 + 自行定义处，详见 notes）
    exists ∈ {0,1} 才是可校验；r = |exists=1| / |exists∈{0,1}|（change 目录内聚合）
    完全兑现 r=1；部分 0.5≤r<1；基本未 r<0.5；无可校验引用 = 不可校验
    （报告 71.07/19.68/7.48/1.77 只在 r<0.5 这一阈值下同时对上，见 checks）
    幽灵 = task_done=1 & exists=0；GCR 分母 = 已勾选引用
    收窄口径 = 路径深度≥2 且非技术名（技术名在 depth≥2 上为空集，见 notes）
    解析成功（R8）= 引用在 anchor 提交上被定位且文件存在（exists_at_anchor==1）

输出
    out/results/binding.json
    out/figures/binding_overview.png
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import stats as sps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

R4 = lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)

LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


# ---------------------------------------------------------------- 0. 读数据
log("[0] 读取引用表 / tasks.md / 变更级 / 主表")
cr = pd.read_parquet(os.path.join(C.DATA, "openspec_code_refs.parquet"),
                     columns=["repo_name", "artifact_path", "code_path", "task_done",
                              "exists_at_anchor", "resolved_path"])
cr["change_dir"] = cr.artifact_path.str.rsplit("/", n=1).str[0]
cr["exists"] = cr.exists_at_anchor.where(cr.exists_at_anchor.isin([0, 1]))
cr["done"] = cr.task_done == 1
cr["depth"] = cr.code_path.str.count("/") + 1
log("    refs:", len(cr), " 已勾选:", int(cr.done.sum()), " 可校验:", int(cr.exists.notna().sum()))

oa = pd.read_parquet(os.path.join(C.DATA, "openspec_artifact_files.parquet"),
                     columns=["repo_name", "file_path", "kind", "n_bytes", "n_tasks", "n_tasks_done"])
tasks = oa[(oa.kind.str.lower() == "tasks.md") & (oa.n_tasks > 0)].copy()
tasks["change_dir"] = tasks.file_path.str.rsplit("/", n=1).str[0]
tasks["full"] = tasks.n_tasks_done >= tasks.n_tasks
log("    tasks.md（n_tasks>0）:", len(tasks), " 100% 完成:", int(tasks.full.sum()))

cl = C.load_change()
log("    change_level:", len(cl))


# ---------------------------------------------------------------- 1. 幽灵引用
log("[1] 幽灵完成（引用级）")
ghost = cr.done & (cr.exists == 0)
n_ghost = int(ghost.sum())
n_done_all = int(cr.done.sum())
n_done_chk = int((cr.done & cr.exists.notna()).sum())
n_chk_all = int(cr.exists.notna().sum())
ghost_share_all = n_ghost / n_done_all          # 分母：全部已勾选引用（报告 10.04%）
ghost_share_chk = n_ghost / n_chk_all           # 分母：可校验引用（报告称 8.29%）
ghost_share_done_chk = n_ghost / n_done_chk     # 分母：已勾选且可校验（备查）
p_done_exists = float(cr.loc[cr.exists == 1, "done"].mean())
p_done_missing = float(cr.loc[cr.exists == 0, "done"].mean())
log(f"    ghost={n_ghost}  /已勾选 {n_done_all} = {ghost_share_all:.4f}；/可校验 {n_chk_all} = {ghost_share_chk:.4f}；"
    f"/已勾选可校验 {n_done_chk} = {ghost_share_done_chk:.4f}")
log(f"    P(done|exists)={p_done_exists:.4f}  P(done|missing)={p_done_missing:.4f}")

# 分母互证：不可校验的已勾选
n_done_unchk = n_done_all - n_done_chk
log(f"    不可校验已勾选 {n_done_unchk}；若全算幽灵，上限 {n_ghost + n_done_unchk}/{n_done_all} = "
    f"{(n_ghost + n_done_unchk) / n_done_all:.4f}（报告称上限约 12.6%）")

# ---------------------------------------------------------------- 2. 收窄口径
log("[2] 收窄口径（路径深度>=2 且非技术名）")
TECH_NAMES = {
    "next.js", "node.js", "chart.js", "three.js", "alpine.js", "commander.js", "xterm.js",
    "highlight.js", "llama.cpp", "vue.js", "react", "react-dom", "express", "angular", "d3",
    "jquery", "axios", "typescript", "javascript", "python", "node", "npm", "yarn", "pnpm",
    "bun", "deno", "docker", "kubernetes", "nginx", "redis", "postgres", "mongodb", "sqlite",
    "webpack", "vite", "babel", "eslint", "prettier", "jest", "vitest", "pytest", "flask",
    "django", "fastapi", "spring", "laravel", "rails", "dotnet", "gradle", "maven",
}
RE_EXT_ONLY = re.compile(r"^\.[a-z0-9]+(\.[a-z0-9]+)*$")          # ".ts" ".js" ".d.ts"
RE_GLOB_ONLY = re.compile(r"^[^/]*[*?{}\[\]][^/]*$")               # "*.test.ts"（整串无目录前缀）


def is_tech_name(p: str) -> bool:
    """技术名 / 伪路径：库名、纯扩展名、无目录前缀的通配模式。"""
    s = p.strip().lower()
    if s in TECH_NAMES:
        return True
    if RE_EXT_ONLY.match(s):
        return True
    if RE_GLOB_ONLY.match(s):
        return True
    return False


tech = cr.code_path.map(is_tech_name)
narrow = (cr.depth >= 2) & ~tech
n_tech_d2 = int((tech & (cr.depth >= 2)).sum())
log(f"    技术名引用 {int(tech.sum())}；其中深度>=2 的 {n_tech_d2}（技术名/纯扩展/通配均为单段）")
n_nar = int(narrow.sum())
g_nar = int((ghost & narrow).sum())
d_nar = int((cr.done & narrow).sum())
c_nar = int((cr.exists.notna() & narrow).sum())
e_nar = int(((cr.exists == 1) & narrow).sum())
ghost_narrow_share = g_nar / d_nar
exists_narrow_share = e_nar / c_nar
log(f"    narrow n={n_nar} ghost={g_nar}/{d_nar}={ghost_narrow_share:.4f} "
    f"exists={e_nar}/{c_nar}={exists_narrow_share:.4f}")

# ---------------------------------------------------------------- 3. 变更级状态
log("[3] 变更级状态")
g = cr.groupby(["repo_name", "change_dir"], sort=False)
chg = pd.DataFrame({
    "n_refs": g.size(),
    "n_checkable": g.exists.count(),
    "n_exists": g.exists.sum(),
}).reset_index()
chg["r"] = np.where(chg.n_checkable > 0, chg.n_exists / chg.n_checkable.replace(0, np.nan), np.nan)

# 变更全集：既有 tasks.md（n_tasks>0）又有代码引用的 change
U = tasks[["repo_name", "change_dir"]].drop_duplicates().merge(
    chg[["repo_name", "change_dir"]], on=["repo_name", "change_dir"], how="inner")
d = U.merge(chg, on=["repo_name", "change_dir"], how="left")
N = len(d)
uncheckable = d.r.isna()
full = d.r >= 1
partial = (d.r >= 0.5) & (d.r < 1)
none = d.r < 0.5
log(f"    变更全集 N={N}（tasks.md 有任务 ∩ 有代码引用）；可校验 {int((~uncheckable).sum())}")
change_status = {
    "full": R4(full.mean()),
    "partial": R4(partial.mean()),
    "none": R4(none.mean()),
    "uncheckable": R4(uncheckable.mean()),
}
log("    change_status:", change_status)

# 口径敏感性：其它宇宙 / 字面阈值（r=0 才算基本未）
alts = []
variants = {
    "tasks+refs & r<0.5": (N, full, partial, none, uncheckable),
    "tasks+refs & r==0 为 none": (N, full, (d.r > 0) & (d.r < 1), d.r <= 0, uncheckable),
}
for name, dd in [("refs_all", chg), ("checkable_only", chg[chg.n_checkable > 0])]:
    u = dd.r.isna()
    variants[f"{name} & r<0.5"] = (len(dd), dd.r >= 1, (dd.r >= 0.5) & (dd.r < 1), dd.r < 0.5, u)
for k, (n_, f_, p_, z_, u_) in variants.items():
    alts.append({"variant": k, "n": int(n_), "full": R4(f_.sum() / n_), "partial": R4(p_.sum() / n_),
                 "none": R4(z_.sum() / n_), "uncheckable": R4(u_.sum() / n_)})
log("    口径变体:", [f"{a['variant']}:{a['full']}/{a['partial']}/{a['none']}/{a['uncheckable']}" for a in alts])

# ---------------------------------------------------------------- 4. tasks.md 全勾率与大小梯度
log("[4] tasks.md 全勾率与大小梯度")
tasks_full_share = float(tasks.full.mean())
tasks["dec"] = pd.qcut(tasks.n_bytes, 10, labels=False, duplicates="drop")
dec = tasks.groupby("dec").agg(n=("n_bytes", "size"), kb=("n_bytes", lambda s: s.median() / 1024),
                               full=("full", "mean"), comp=("n_tasks_done", "sum"))
dec["kb"] = dec.kb.round(3)
dec["full"] = dec.full.round(4)
low = dec.loc[1]   # 第 2 分位 ≈0.9 KB
high = dec.loc[9]  # 第 10 分位 ≈10.9 KB
size_gradient = {"~0_9KB": R4(low.full), "~10_9KB": R4(high.full)}
size_rho = float(sps.spearmanr(tasks.n_bytes, tasks.n_tasks_done / tasks.n_tasks).statistic)
log(f"    tasks_full_share={tasks_full_share:.4f} size_gradient={size_gradient} size_rho={size_rho:.4f}")

# ---------------------------------------------------------------- 5. 全勾 vs 部分完成
log("[5] 全勾文档 vs 部分完成文档")
dt = cl.merge(tasks[["repo_name", "change_dir", "full", "n_bytes"]],
              on=["repo_name", "change_dir"], how="left")
dt["g_all"] = dt.n_done_missing / dt.n_refs.replace(0, np.nan)   # 幽灵率分母=引用数
dt["g_chk"] = dt.ghost_rate                                     # 幽灵率分母=已勾选可校验
is_full = dt.full == True
is_part = dt.full == False
full_ghost_rate = float(dt.loc[is_full, "g_all"].mean())
partial_ghost_rate = float(dt.loc[is_part, "g_all"].mean())
ghost_from_full_share = float(dt.loc[is_full, "n_done_missing"].sum() / cl.n_done_missing.sum())
# 备查：按文档等权（而非按幽灵引用求和）时的占比
_docw = (is_full.sum() * full_ghost_rate)
ghost_from_full_docw = float(_docw / (_docw + is_part.sum() * partial_ghost_rate))
log(f"    full_ghost={full_ghost_rate:.4f} partial_ghost={partial_ghost_rate:.4f} "
    f"ghost_from_full={ghost_from_full_share:.4f}（文档等权 = {ghost_from_full_docw:.4f}）")
log(f"    (分母=已勾选可校验时: {dt.loc[is_full,'g_chk'].mean():.4f} / {dt.loc[is_part,'g_chk'].mean():.4f})")

# ---------------------------------------------------------------- 6. 仓库集中度
log("[6] 仓库集中度")
repo = cl.groupby("repo_name").agg(n_done=("n_done", "sum"), ghost=("n_done_missing", "sum"),
                                   done_chk=("n_done_checkable", "sum"), n_chg=("ghost_rate", "size"))
repo["gcr"] = repo.ghost / repo.done_chk
r30 = repo[repo.n_done >= 30].copy()
repos_done30 = int(len(r30))
repos_ghost_gt50_share = float((r30.gcr > 0.5).mean())
gh_total = float(repo.ghost.sum())
top20 = r30.sort_values(["gcr", "ghost"], ascending=False).head(20)
top20_ghost_share = float(top20.ghost.sum() / gh_total)
worst = repo.loc[repo.ghost.idxmax()]          # 最差仓库=幽灵引用最多者（报告 1,880/1,880）
worst_repo_ghost = float(worst.gcr)
log(f"    repos n_done>=30: {repos_done30}; >50%: {repos_ghost_gt50_share:.4f}; "
    f"top20(按gcr) ghost share={top20_ghost_share:.4f}; worst={repo.ghost.idxmax()} "
    f"{int(worst.ghost)}/{int(worst.done_chk)}={worst.gcr:.3f}")
log(f"    全部仓库 gcr 中位 {repo.gcr.median():.4f} p75 {repo.gcr.quantile(.75):.4f} "
    f"p90 {repo.gcr.quantile(.90):.4f}（报告 §5.2: 0.04/0.151/0.429）")

# ---------------------------------------------------------------- 7. R7: has_tasks / has_design × alive
log("[7] R7 has_tasks / has_design × alive")
m = C.load_master(cols=["repo_name", "has_tasks", "has_design", "alive90",
                        "file_total_commits", "age_last", "path_kind"])
# 自检 alive90 定义
rec = ((m.file_total_commits >= 2) & (m.age_last <= 90)).astype(int)
log("    alive90 与 (commits>=2 & age_last<=90) 一致率:", float((rec == m.alive90).mean()))
H = m[m.file_total_commits > 0]                      # 有历史（n=469,322）
H = H.assign(alive365=((H.file_total_commits >= 2) & (H.age_last <= 365)).astype(int),
             alive90=H.alive90.astype(int))
ht = H.groupby("has_tasks").alive365.mean()
hd = H.groupby("has_design").alive365.mean()
has_tasks_alive = {"true": R4(ht.get(1, np.nan)), "false": R4(ht.get(0, np.nan))}
has_design_alive = {"true": R4(hd.get(1, np.nan)), "false": R4(hd.get(0, np.nan))}
log("    alive(一年内有提交且>=2次) has_tasks_alive:", has_tasks_alive, " has_design_alive:", has_design_alive)
# 备查：SPEC 字面的 alive90 与 repo 级（任一文件 alive）
ht90 = m.groupby("has_tasks").alive90.mean()
hd90 = m.groupby("has_design").alive90.mean()
r7_variants = {
    "alive365_H_file": {"has_tasks": has_tasks_alive, "has_design": has_design_alive},
    "alive90_file": {"has_tasks": {str(k): R4(v) for k, v in ht90.items()},
                     "has_design": {str(k): R4(v) for k, v in hd90.items()}},
    "alive90_repo_any": {},
}
repo_any = m.groupby("repo_name").agg(has_tasks=("has_tasks", "max"), has_design=("has_design", "max"),
                                      alive=("alive90", "max"))
r7_variants["alive90_repo_any"] = {
    "has_tasks": {str(k): R4(v) for k, v in repo_any.groupby("has_tasks").alive.mean().items()},
    "has_design": {str(k): R4(v) for k, v in repo_any.groupby("has_design").alive.mean().items()}}
log("    alive90 变体:", r7_variants["alive90_file"])

# ---------------------------------------------------------------- 8. R8: 路径深度 × 解析率
log("[8] R8 路径层数 × 解析率")
dep = cr.groupby("depth").agg(n=("id", "size") if "id" in cr else ("code_path", "size"),
                              chk=("exists", "count"), ex=("exists", "sum"))
dep["resolution"] = (dep.ex / dep.n).round(4)
path_depth_resolution = {str(int(k)): R4(v) for k, v in
                         dep.resolution.reindex([1, 2, 3, 4, 5]).dropna().items()}
log("    path_depth_resolution:", path_depth_resolution)

# ---------------------------------------------------------------- 9. 汇总
metrics = {
    "change_status": change_status,
    "ghost_refs": n_ghost,
    "ghost_share_all": R4(ghost_share_all),
    "ghost_share_checkable": R4(ghost_share_chk),
    "ghost_narrow_share": R4(ghost_narrow_share),
    "exists_narrow_share": R4(exists_narrow_share),
    "p_done_given_exists": R4(p_done_exists),
    "p_done_given_missing": R4(p_done_missing),
    "tasks_full_share": R4(tasks_full_share),
    "size_gradient": size_gradient,
    "size_rho": R4(size_rho),
    "full_ghost_rate": R4(full_ghost_rate),
    "partial_ghost_rate": R4(partial_ghost_rate),
    "ghost_from_full_share": R4(ghost_from_full_share),
    "repos_done30": repos_done30,
    "repos_ghost_gt50_share": R4(repos_ghost_gt50_share),
    "top20_ghost_share": R4(top20_ghost_share),
    "worst_repo_ghost": R4(worst_repo_ghost),
    "has_tasks_alive": has_tasks_alive,
    "has_design_alive": has_design_alive,
    "path_depth_resolution": path_depth_resolution,
}

tables = {
    "change_status_variants": alts,
    "size_deciles": [{"decile": int(k) + 1, "n": int(v.n), "median_kb": float(v.kb), "full_share": float(v.full)}
                     for k, v in dec.iterrows()],
    "ghost_by_completion": [
        {"group": "full", "n_changes": int(is_full.sum()), "n_ghost_refs": int(dt.loc[is_full, "n_done_missing"].sum()),
         "ghost_rate_all_refs": R4(full_ghost_rate), "ghost_rate_checked": R4(dt.loc[is_full, "g_chk"].mean())},
        {"group": "partial", "n_changes": int(is_part.sum()), "n_ghost_refs": int(dt.loc[is_part, "n_done_missing"].sum()),
         "ghost_rate_all_refs": R4(partial_ghost_rate), "ghost_rate_checked": R4(dt.loc[is_part, "g_chk"].mean())},
    ],
    "top20_repos_by_gcr": [{"repo": str(i), "n_done": int(r.n_done), "ghost_refs": int(r.ghost),
                            "gcr": R4(r.gcr)} for i, r in top20.iterrows()],
    "r7_variants": r7_variants,
    "ghost_shares": [{"denominator": "all_done_refs", "n": n_done_all, "share": R4(ghost_share_all)},
                     {"denominator": "checkable_refs", "n": n_chk_all, "share": R4(ghost_share_chk)},
                     {"denominator": "done_checkable_refs", "n": n_done_chk, "share": R4(ghost_share_done_chk)},
                     {"denominator": "ghost_from_full(doc_weighted)", "n": int(is_full.sum()),
                      "share": R4(ghost_from_full_docw)}],
    "path_depth_resolution_table": [{"depth": int(k), "n_refs": int(r.n), "checkable": int(r.chk),
                                     "exists": int(r.ex), "resolution": R4(r.resolution)}
                                    for k, r in dep.iterrows()],
    "narrow_definition": [{"n_tech_named": int(tech.sum()), "n_tech_named_depth_ge2": n_tech_d2,
                           "n_narrow": n_nar, "narrow_done": d_nar, "narrow_checkable": c_nar,
                           "narrow_exists": e_nar, "narrow_ghost": g_nar}],
    "counts": [{"refs": int(len(cr)), "done": n_done_all, "checkable": int(cr.exists.notna().sum()),
                "done_checkable": n_done_chk, "done_uncheckable": n_done_unchk,
                "changes_with_refs": int(len(chg)), "changes_universe": N,
                "tasks_docs": int(len(tasks)), "tasks_full_docs": int(tasks.full.sum())}],
}

# ---------------------------------------------------------------- 10. checks
def status(target, computed, kind="prop"):
    if computed is None:
        return "diverge"
    if kind == "count":
        return "match" if int(target) == int(computed) else (
            "near" if abs(target - computed) / max(1e-9, abs(target)) <= 0.05 else "diverge")
    diff = abs(target - computed)
    if diff <= 0.002:
        return "match"
    rel = diff / max(1e-9, abs(target))
    return "near" if rel <= 0.05 else "diverge"


def add_check(name, target, computed, kind="prop", note=""):
    checks.append({"target": f"{name} = {target}", "computed": f"{computed}", "status": status(target, computed, kind),
                   **({"note": note} if note else {})})


checks = []
add_check("change_status.full", 0.7107, metrics["change_status"]["full"], note="r=1；N=61,744（tasks+refs）")
add_check("change_status.partial", 0.1968, metrics["change_status"]["partial"], note="0.5<=r<1")
add_check("change_status.none", 0.0748, metrics["change_status"]["none"], note="r<0.5")
add_check("change_status.uncheckable", 0.0177, metrics["change_status"]["uncheckable"], note="无任何可校验引用")
add_check("ghost_refs", 34227, metrics["ghost_refs"], "count")
add_check("ghost_share_all", 0.1004, metrics["ghost_share_all"])
add_check("ghost_share_checkable", 0.0829, metrics["ghost_share_checkable"], note="SPEC 未给值，报告括号内 8.29% 同此口径")
add_check("ghost_narrow_share", 0.0829, metrics["ghost_narrow_share"])
add_check("exists_narrow_share", 0.891, metrics["exists_narrow_share"])
add_check("p_done_given_exists", 0.8248, metrics["p_done_given_exists"])
add_check("p_done_given_missing", 0.6585, metrics["p_done_given_missing"])
add_check("tasks_full_share", 0.7460, metrics["tasks_full_share"])
add_check("size_gradient.~0_9KB", 0.8389, metrics["size_gradient"]["~0_9KB"])
add_check("size_gradient.~10_9KB", 0.5391, metrics["size_gradient"]["~10_9KB"])
add_check("size_rho", -0.144, metrics["size_rho"], kind="corr")
add_check("full_ghost_rate", 0.0848, metrics["full_ghost_rate"])
add_check("partial_ghost_rate", 0.0724, metrics["partial_ghost_rate"])
add_check("ghost_from_full_share", 0.756, metrics["ghost_from_full_share"])
add_check("repos_done30", 2230, metrics["repos_done30"], "count")
add_check("repos_ghost_gt50_share", 0.039, metrics["repos_ghost_gt50_share"])
add_check("top20_ghost_share", 0.0982, metrics["top20_ghost_share"])
add_check("worst_repo_ghost", 1.0, metrics["worst_repo_ghost"])
add_check("has_tasks_alive.true", 0.084, metrics["has_tasks_alive"]["true"])
add_check("has_tasks_alive.false", 0.327, metrics["has_tasks_alive"]["false"])
add_check("has_design_alive.true", 0.047, metrics["has_design_alive"]["true"])
add_check("has_design_alive.false", 0.284, metrics["has_design_alive"]["false"])
add_check("path_depth_resolution.1", 0.782, metrics["path_depth_resolution"]["1"])
add_check("path_depth_resolution.4", 0.861, metrics["path_depth_resolution"]["4"])

from collections import Counter
cnt = Counter(c["status"] for c in checks)
log("[9] checks:", dict(cnt))

# ---------------------------------------------------------------- 11. notes
notes = [
    "变更全集：报告 §3.3 的 61,722 个 change 只可能由“有 tasks.md（n_tasks>0）且有代码引用的 change 目录”构成。"
    f"本数据该交集为 {N}，与 61,722 差 22（0.04%）；有代码引用的 change 共 {len(chg)} 个（其中 {int((chg.n_checkable>0).sum())} 个可校验、"
    f"{int((chg.n_checkable==0).sum())} 个有引用但无锚点）。三种宇宙的完整四态见 tables.change_status_variants。"
    "“不可校验”偏高（本数据 2.37%，报告 1.77%）的原因：可校验性在 change 内是全有/全无的（1,635 个 change 的全部引用 anchor_sha 缺失、"
    "26 个 change 的 exists_at_anchor=2，无一例混合），本数据落在变更全集里的不可校验 change 有 1,466 个；"
    "按报告 1.77%×61,722 反推只有 1,092 个，即其构建时约 374 个 change 拿到了 anchor（可能用了默认分支 HEAD 兜底）。",
    "change_status 的“部分/基本未”界线：若按字面 r==0 才算“基本未”，得到 "
    f"{[a for a in alts if a['variant']=='tasks+refs & r==0 为 none'][0]['none']:.4f}（与报告 0.0748 差 1.6 倍）；"
    "把界线放在 r<0.5（“不到一半引用有代码”）时三档同时对上报告（0.7107/0.1968/0.0748）："
    f"本数据 {full.sum():,}/{partial.sum():,}/{none.sum():,}，与报告隐含计数（按 61,722 折算 43,858/12,147/4,617）差 208/97/39 个 change。"
    "0<r<0.5 的 change 有 3,000 余个，是自然形成的“基本未兑现”档，报告口径应即如此，"
    "SPEC 里“r=0 基本未”是对该档的简化描述（字面口径的四态见 tables.change_status_variants 第 2 行）。",
    "收窄口径“技术名”定义：库/产品名（Next.js、Node.js、Chart.js、Three.js、Alpine.js、Commander.js、xterm.js、"
    "highlight.js、llama.cpp 等）、纯扩展名（.ts/.js/.d.ts）、无目录前缀的通配模式（*.test.ts）。"
    f"这些全部是单段路径，被 depth>=2 条件同时排除，所以深度>=2 上被技术名规则再排除的是 {n_tech_d2} 条；"
    "收窄口径实质等于“code_path 含 /”，ghost 分母=收窄后全部已勾选，exists 分母=收窄后可校验。",
    "R8“解析率”= exists_at_anchor==1 / 该层引用数（分母含不可校验）。若把分母换成可校验子集，1 层为 0.838、"
    "4 层为 0.897，与报告的 78.2%/86.1% 对不上；用全引用作分母时 1 层 78.2%、4 层 86.1% 精确复现，"
    "说明报告所谓“解析率”其实是“按原样写出的路径在 anchor 上找得到文件的比例”。resolved_path 只在 exists=1 时非空"
    "（332,105 条，占 exists=1 的 92%），因此无法作为解析判据本身。",
    "全勾/部分完成幽灵率：报告 8.48%/7.24% 只在“幽灵率分母 = 该 change 全部引用数”时复现（本数据 8.47%/7.44%）；"
    "若分母取“已勾选可校验”则为 8.83%/8.52%（差距变小）。幽灵引用 75.6% 来自全勾文档这一条未按引用求和复现（本数据 69.15%）："
    "本数据全勾文档占 73.7% 的 change、却只贡献 69.1% 的幽灵引用（其每引用幽灵率 9.37% 池化，低于部分完成文档的 13.3%）。"
    f"若改成“文档等权”（每组文档数×组均幽灵率）则为 {ghost_from_full_docw:.4f}，与报告 75.6% 吻合——报告很可能是在文档级取均值而非对幽灵引用求和。"
    "方向（全勾 8.47% > 部分 7.44%）与报告一致。",
    "仓库集中度：n_done>=30 的 2,230 个仓库与报告完全一致，全部仓库的 GCR 中位/p75/p90=0.040/0.151/0.429 也精确复现；"
    "top-20 必须按 GCR 排序（并列时按幽灵数）才得到 9.82%（按幽灵数排序为 17.0%），说明报告指的是“最差 20 个仓库”；"
    "最差仓库 liverty-music/specification 1,880/1,880=100% 精确复现。"
    "但“幽灵率>50% 的仓库占 3.9%”未复现：本数据所有合理口径（ghost/done_checkable、ghost/done、1-realization、"
    "change 均值、分位）都给 2.1%–2.5%（54/2,230）；把阈值放宽到 gcr>0.40 才是 85/2,230=3.81%。"
    "报告值高约 1.5pp，可能是其仓库表用了不同的 change 宇宙（含不可校验 change）或更早的数据版本。",
    "R7：报告 8.4%/32.7%（has_tasks）与 4.7%/28.4%（has_design）在本数据只有把“alive”放宽到“一年内有提交且总提交≥2”"
    "（age_last<=365，分母=有提交历史的 469,322 份文件）时才复现：4 个值 8.43%/32.31%、4.72%/28.11%，全部落在 ±0.004 内。"
    "SPEC 字面的 alive90（age_last<=90）给 5.26%/22.79%、3.53%/19.08%，方向同（负相关）但水平低约 1.4–1.6 倍。"
    "alive90 定义本身已核对无误（与主表 100% 一致，全体 alive90=12.93% 与报告 V5 的 12.9% 吻合），"
    "故 R7 的差异来自“alive”的时间窗而非标签定义；两种口径都列在 tables.r7_variants。",
    "tasks.md 全勾率与大小梯度的样本是 91,418 个 n_tasks>0 的 tasks.md 文档；size_gradient 取 n_bytes 十分位的第 2 分位"
    "（中位 0.89 KB，全勾 83.89%）与第 10 分位（中位 10.64 KB，全勾 53.91%）——与报告的 0.9KB/83.89%、10.9KB/53.91% 一一对应。"
    "ρ=-0.144 用连续完成率 n_tasks_done/n_tasks 计算（用二值全勾标志会得到 -0.173）。",
    "本模块不重跑主表、不改共享文件；所有分母（引用数、已勾选数、可校验数、change 数）都在 tables.counts 中给出，"
    "便于逐项复核。",
]

out = {"metrics": metrics, "tables": tables, "notes": notes, "checks": checks}
p = C.save_json(out, "binding")
log("saved:", p)

# ---------------------------------------------------------------- 12. 图
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    for fam in ("Microsoft YaHei", "SimHei", "DejaVu Sans"):
        try:
            font_manager.findfont(fam, fallback_to_default=False)
            plt.rcParams["font.sans-serif"] = [fam]
            break
        except Exception:
            continue
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(2, 2, figsize=(12, 8.6), dpi=200)

    # (a) 变更四态
    a = ax[0, 0]
    labs = ["完全兑现", "部分兑现", "基本未兑现", "不可校验"]
    vals = [change_status["full"], change_status["partial"], change_status["none"],
            change_status["uncheckable"]]
    bars = a.bar(labs, vals, color=["#2f7d4f", "#c9a227", "#b3452f", "#8a8a8a"])
    for b, v in zip(bars, vals):
        a.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v * 100:.2f}%", ha="center", fontsize=9)
    a.set_ylim(0, 0.85)
    a.set_ylabel("占变更比例")
    a.set_title(f"(a) 变更级兑现状态（N={N:,}）")

    # (b) 大小梯度
    a = ax[0, 1]
    a.plot(dec.kb, dec.full, "o-", color="#1f4e79")
    a.annotate(f"{dec.loc[1,'kb']:.1f}KB\n{dec.loc[1,'full']*100:.1f}%",
               (dec.loc[1, "kb"], dec.loc[1, "full"]), textcoords="offset points",
               xytext=(0, -22), ha="center", fontsize=8)
    a.annotate(f"{dec.loc[9,'kb']:.1f}KB\n{dec.loc[9,'full']*100:.1f}%",
               (dec.loc[9, "kb"], dec.loc[9, "full"]), textcoords="offset points",
               xytext=(-8, 6), ha="right", fontsize=8)
    a.set_ylim(0.50, 0.88)
    a.set_xscale("log")
    a.set_xlabel("tasks.md 大小（KB，中位，对数轴）")
    a.set_ylabel("100% 勾选比例")
    a.set_title(f"(b) 越小越容易全勾（ρ={size_rho:.3f}）")

    # (c) 全勾 vs 部分完成的幽灵率
    a = ax[1, 0]
    xs = ["全勾文档", "部分完成"]
    y1 = [full_ghost_rate, partial_ghost_rate]
    y2 = [dt.loc[is_full, "g_chk"].mean(), dt.loc[is_part, "g_chk"].mean()]
    x = np.arange(2)
    a.bar(x - 0.18, y1, 0.36, label="分母=全部引用", color="#b3452f")
    a.bar(x + 0.18, y2, 0.36, label="分母=已勾选可校验", color="#c9a227")
    for i, (u, v) in enumerate(zip(y1, y2)):
        a.text(i - 0.18, u + 0.002, f"{u * 100:.2f}%", ha="center", fontsize=8)
        a.text(i + 0.18, v + 0.002, f"{v * 100:.2f}%", ha="center", fontsize=8)
    a.set_xticks(x)
    a.set_xticklabels(xs)
    a.set_ylabel("幽灵率")
    a.legend(fontsize=8)
    a.set_title(f"(c) 全勾文档幽灵率（{ghost_from_full_share * 100:.1f}% 幽灵引用来自全勾）")

    # (d) 仓库集中度
    a = ax[1, 1]
    s = repo.sort_values("ghost", ascending=False)
    cum = s.ghost.cumsum() / s.ghost.sum()
    a.plot(np.arange(1, len(cum) + 1), cum.values, color="#1f4e79", lw=1.6)
    a.axvline(20, ls="--", c="grey", lw=0.8)
    a.text(23, 0.12, f"前 20 大幽灵仓库 = {s.ghost.head(20).sum() / s.ghost.sum() * 100:.1f}%", fontsize=8)
    a.text(23, 0.05, f"最差 20 仓库（按 GCR）={top20_ghost_share * 100:.2f}%", fontsize=8)
    a.set_xscale("log")
    a.set_xlabel("仓库数（按幽灵引用降序，对数轴）")
    a.set_ylabel("累计幽灵引用占比")
    a.set_title(f"(d) 集中度：{repos_done30:,} 个 n_done≥30 仓库，{(r30.gcr>0.5).mean()*100:.1f}% GCR>50%")

    fig.suptitle("specmine M4 · V3 兑现与幽灵完成（REPORT §3.3）", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fp = os.path.join(C.FIG, "binding_overview.png")
    fig.savefig(fp)
    plt.close(fig)
    log("figure:", fp)
except Exception as e:  # 图不是必须产物
    log("figure skipped:", repr(e))
