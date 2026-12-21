# -*- coding: utf-8 -*-
"""S12 论文用出表：把 final_code 变成 RQ3 能直接用的一张表 + 一段英文。

口径
    路径缺失（= 发布标签的定义）  G1 + G6
    真实缺失（更严，论文的主张）  G1
    不构成幽灵                G2/G4/G5/G8/G9
    排除                      G7

用法
    python 12_report.py --tier paper
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np
import pandas as pd

import common as C

CODE_LABEL = {
    "G1": "truly missing",
    "G2": "exists at another path",
    "G4": "implemented in another repo",
    "G5": "not a code path",
    "G6": "created after the anchor",
    "G8": "deletion / rename task",
    "G9": "glob expands to real files",
}
PATH_ABSENT = {"G1", "G6"}
TRUE_GHOST = {"G1"}
EXCLUDE = {"G7", "", "E4"}
NOT_GHOST = {"G2", "G4", "G5", "G8", "G9"}


def wilson(k: float, n: float, z: float = 1.96):
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="paper")
    ap.add_argument("--reps", type=int, default=2000)
    a = ap.parse_args()

    s = pd.read_csv(os.path.join(C.DATA, f"sample_{a.tier}.csv"), dtype=str).fillna("")
    s["weight"] = pd.to_numeric(s.weight, errors="coerce").fillna(1.0)
    s["archived"] = s.archived.str.lower().isin(["1", "true"])
    s["final_code"] = s.final_code.str.strip().str.upper()

    cr = C.load_refs()
    d = cr[cr.done & cr.exists.notna()]
    pop = {
        "done_all": int(cr.done.sum()),
        "done_checkable": int(len(d)),
        "ghost_archived": int(((d.exists == 0) & d.archived).sum()),
        "ghost_proposed": int(((d.exists == 0) & (~d.archived)).sum()),
        "exists_checkable": int((d.exists == 1).sum()),
        "ghost_total": int((d.exists == 0).sum()),
    }

    g = s[(s.part == "ghost") & (~s.final_code.isin(EXCLUDE))]
    e = s[(s.part == "exists") & (~s.final_code.isin(EXCLUDE))]

    def wshare(mask, df):
        w = df.weight.to_numpy(float)
        return float((mask.to_numpy(float) * w).sum() / w.sum()) if w.sum() > 0 else float("nan")

    res = {"tier": a.tier, "population": pop,
           "n_ghost_evaluable": int(len(g)), "n_exists_evaluable": int(len(e)),
           "n_ghost_repos": int(g.repo_name.nunique()),
           "n_unverifiable": int((s.final_code == "G7").sum() + (s.final_code == "E4").sum())}

    # ---- 判定码分布（加权）
    dist = {}
    for code in ["G1", "G2", "G4", "G5", "G6", "G8", "G9"]:
        sh = wshare(g.final_code == code, g)
        dist[code] = {"share": sh, "label": CODE_LABEL.get(code, code),
                      "implied_n": sh * pop["ghost_total"] if sh == sh else float("nan")}
    res["ghost_code_dist"] = dist

    # ---- PPV
    res["ppv_path_absent"] = wshare(g.final_code.isin(PATH_ABSENT), g)
    res["ppv_true_ghost"] = wshare(g.final_code.isin(TRUE_GHOST), g)
    for lab, mask in [("archived", g.archived), ("proposed", ~g.archived)]:
        sub = g[mask]
        res[f"ppv_true_ghost_{lab}"] = wshare(sub.final_code.isin(TRUE_GHOST), sub) if len(sub) else float("nan")
        res[f"ppv_path_absent_{lab}"] = wshare(sub.final_code.isin(PATH_ABSENT), sub) if len(sub) else float("nan")
        res[f"n_{lab}"] = int(len(sub))

    # ---- 漏检
    res["fn"] = wshare(e.final_code.isin({"E2", "E3"}), e) if len(e) else float("nan")
    res["fn_upper95_rule3"] = 3.0 / len(e) if len(e) else float("nan")

    # ---- 校正率
    def corrected(ppv_key):
        p = res[ppv_key]
        gh = (pop["ghost_archived"] * res["ppv_true_ghost_archived"] +
              pop["ghost_proposed"] * res["ppv_true_ghost_proposed"]) if ppv_key == "ppv_true_ghost" \
            else pop["ghost_total"] * p
        tot = gh + pop["exists_checkable"] * res["fn"]
        return tot, tot / pop["done_checkable"], tot / pop["done_all"]

    for key, tag in [("ppv_true_ghost", "true_ghost"), ("ppv_path_absent", "path_absent")]:
        tot, r1, r2 = corrected(key)
        res[f"corrected_{tag}"] = {"count": tot, "rate_checkable": r1, "rate_alldone": r2}

    # ---- 聚类 bootstrap（每仓 1 条，等价于按引用重抽）
    rng = np.random.default_rng(C.SEED)
    repos = s.repo_name.unique()
    boots = []
    for _ in range(a.reps):
        pick = rng.choice(repos, size=len(repos), replace=True)
        idx = np.concatenate([np.where(s.repo_name == r)[0] for r in pick])
        bb = s.iloc[idx]
        gb = bb[(bb.part == "ghost") & (~bb.final_code.isin(EXCLUDE))]
        eb = bb[(bb.part == "exists") & (~bb.final_code.isin(EXCLUDE))]
        if len(gb) == 0:
            continue
        pb = wshare(gb.final_code.isin(TRUE_GHOST), gb)
        pa = wshare(gb.final_code.isin(PATH_ABSENT), gb)
        fnb = wshare(eb.final_code.isin({"E2", "E3"}), eb) if len(eb) else 0.0
        boots.append((pb, pa, fnb,
                      (pop["ghost_total"] * pb + pop["exists_checkable"] * fnb) / pop["done_checkable"]))
    b = np.array(boots, float)
    def ci(col):
        v = b[:, col][~np.isnan(b[:, col])]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [None, None]
    res["ci95"] = {"ppv_true_ghost": ci(0), "ppv_path_absent": ci(1),
                   "fn": ci(2), "corrected_rate_checkable": ci(3)}
    lo, hi = wilson(res["ppv_true_ghost"] * len(g), len(g))
    res["wilson_ppv"] = [lo, hi]

    os.makedirs(C.RES, exist_ok=True)
    with open(os.path.join(C.RES, f"paper_rq3_{a.tier}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)

    # ---- markdown
    def pct(x):
        return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x*100:.1f}%"
    lines = []
    lines.append(f"# RQ3 验证结果（{a.tier}）\n")
    lines.append(f"- ghost 桶可判定 **{res['n_ghost_evaluable']}** 条 / {res['n_ghost_repos']} 仓库"
                 f"（不可验证 {res['n_unverifiable']} 条，已排除）")
    lines.append(f"- exists 桶可判定 **{res['n_exists_evaluable']}** 条\n")
    lines.append("## 被标为 ghost 的引用，到底怎么了\n")
    lines.append("| 判定 | 含义 | 占比 | 外推到 34,227 条 | 是否算幽灵 |")
    lines.append("|---|---|---|---|---|")
    for code, v in dist.items():
        yn = "✅" if code in TRUE_GHOST else ("⚠️" if code == "G6" else "❌")
        lines.append(f"| {code} | {v['label']} | {pct(v['share'])} | ≈{int(round(v['implied_n'])):,} | {yn} |")
    lines.append("")
    lines.append("## 关键口径\n")
    lines.append("| 量 | 值 | 95% CI |")
    lines.append("|---|---|---|")
    lines.append(f"| PPV（真实缺失，G1） | {pct(res['ppv_true_ghost'])} | "
                 f"{pct(res['ci95']['ppv_true_ghost'][0])}–{pct(res['ci95']['ppv_true_ghost'][1])} |")
    lines.append(f"| PPV（G1+G6，含锚点后才创建） | {pct(res['ppv_path_absent'])} | "
                 f"{pct(res['ci95']['ppv_path_absent'][0])}–{pct(res['ci95']['ppv_path_absent'][1])} |")
    lines.append(f"| PPV · 归档子集 | {pct(res['ppv_true_ghost_archived'])} | — |")
    lines.append(f"| PPV · 未归档子集 | {pct(res['ppv_true_ghost_proposed'])} | — |")
    lines.append(f"| 漏检 FN（exists 桶） | {pct(res['fn'])} | 0–{pct(res['fn_upper95_rule3'])} |")
    lines.append(f"| 校正后发生率（真实缺失口径） | {pct(res['corrected_true_ghost']['rate_checkable'])} | "
                 f"{pct(res['ci95']['corrected_rate_checkable'][0])}–"
                 f"{pct(res['ci95']['corrected_rate_checkable'][1])} |")
    lines.append(f"| 发布值（对照） | 10.3% | — |")
    lines.append("")
    # ---- 分类口径敏感性
    lines.append("## 口径敏感性（4.9% 与 10.3% 不是对错问题，是口径问题）\n")
    lines.append("| 什么算幽灵 | PPV | 校正后发生率 |")
    lines.append("|---|---|---|")
    n_all = len(g)
    for lab, codes in [("仅 G1（本报告采用）", {"G1"}),
                       ("G1 + G5（非路径引用也算）", {"G1", "G5"}),
                       ("G1 + G5 + G8（再加删除类）", {"G1", "G5", "G8"}),
                       ("全部（= 发布口径）", {"G1", "G2", "G5", "G6", "G8", "G9"})]:
        k = int(g.final_code.isin(codes).sum())
        ppv = k / n_all if n_all else float("nan")
        lines.append(f"| {lab} | {ppv*100:.1f}% | "
                     f"{pop['ghost_total']*ppv/pop['done_checkable']*100:.1f}% |")
    lines.append("")
    with open(os.path.join(C.RES, f"paper_rq3_{a.tier}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    print(f"\n-> results/paper_rq3_{a.tier}.json / .md")


if __name__ == "__main__":
    main()
