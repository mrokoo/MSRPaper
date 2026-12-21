# -*- coding: utf-8 -*-
"""S4 汇总：PPV / 漏检 / 校正率 / 聚类 bootstrap / 编码者一致性。

口径
    G1 真实缺失          -> 真 ghost
    G6 事后实现          -> 严格口径下也算 ghost（锚点上确实不存在），但单列
    G2/G3/G4 位置/跨仓    -> 解析失败，不算 ghost
    G5 非路径            -> 解析噪声，不算 ghost
    G7 不可验证          -> 排除
后分层
    归档 change 的 ghost 率 9.0%，未归档 17.7%，两者必须分别估计再合成。

用法
    python 04_score.py --tier pilot
    python 04_score.py --tier main --source h1
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

import common as C

AI2CODE = {
    "implemented_here": "E1",
    "implemented_elsewhere": "G2",
    "not_found": "G1",
    "not_a_path": "G5",
    "implemented_later": "G6",
    "stub_only": "E2",
    "unrelated_existing": "E3",
    "deletion_task": "G8",
    "glob_expands": "G9",
    "unverifiable": "G7",
}
GHOST_STRICT = {"G1", "G6"}
GHOST_SUB = {"G1"}
UNVERIFIABLE = {"G7", "E4", ""}


def pick_code(row, source: str) -> str:
    fc = str(row.get("final_code") or "").strip()      # 已合并的最终码优先
    if fc:
        return fc
    if source == "h1":
        v = str(row.get("adjudicated") or row.get("h1_verdict") or "").strip()
    else:
        v = str(row.get("ai_verdict") or "").strip()
        v = AI2CODE.get(v, v)
    return v


def _wmean(y: np.ndarray, w: np.ndarray) -> float:
    s = w.sum()
    return float((y * w).sum() / s) if s > 0 else float("nan")


def estimate(df: pd.DataFrame, pop: dict, rng=None) -> dict:
    """在给定（可能已被 bootstrap 重抽的）数据上算 PPV / FN / 校正率。

    不可验证（G7/E4/空）从分母中剔除——它们既不是 ghost 也不是"有实现"，
    把它们当 0 会系统性压低 PPV。丢失的部分用上下界单独报告。
    """
    df = df[~df.code.isin(UNVERIFIABLE)]
    g = df[df.part == "ghost"]
    e = df[df.part == "exists"]

    out = {}
    for lab, mask in [("archived", g.archived == 1), ("proposed", g.archived == 0)]:
        sub = g[mask]
        y = sub.is_ghost_strict.to_numpy(float)
        w = sub.weight.to_numpy(float)
        out[f"ppv_{lab}"] = _wmean(y, w) if len(sub) else float("nan")
        out[f"ppv_{lab}_unw"] = float(y.mean()) if len(sub) else float("nan")
        out[f"n_{lab}"] = int(len(sub))
    y = g.is_ghost_strict.to_numpy(float)
    out["ppv_overall"] = _wmean(y, g.weight.to_numpy(float)) if len(g) else float("nan")
    out["ppv_overall_unw"] = float(y.mean()) if len(g) else float("nan")

    yfn = e.is_ghost_strict.to_numpy(float)
    out["fn"] = _wmean(yfn, e.weight.to_numpy(float)) if len(e) else float("nan")
    out["fn_unw"] = float(yfn.mean()) if len(e) else float("nan")
    out["fn_upper95_rule3"] = (3.0 / len(e)) if len(e) else float("nan")
    out["n_exists"] = int(len(e))

    gh_a = pop["ghost_archived"] * out["ppv_archived"]
    gh_p = pop["ghost_proposed"] * out["ppv_proposed"]
    gh_e = pop["exists_checkable"] * out["fn"]
    corr = gh_a + gh_p + gh_e
    out["corrected_ghost"] = corr
    out["corrected_rate_checkable"] = corr / pop["done_checkable"]
    out["corrected_rate_alldone"] = corr / pop["done_all"]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["pilot", "main", "spread", "paper"], default="pilot")
    ap.add_argument("--source", choices=["auto", "h1", "ai"], default="auto")
    ap.add_argument("--reps", type=int, default=1000)
    a = ap.parse_args()

    s = pd.read_csv(os.path.join(C.DATA, f"sample_{a.tier}.csv"), dtype=str).fillna("")
    s["weight"] = pd.to_numeric(s["weight"], errors="coerce").fillna(1.0)
    s["archived"] = s["archived"].astype(str).str.strip().str.lower().isin(["1", "true"])

    has_h1 = (s.get("adjudicated", pd.Series(dtype=str)).astype(str).str.strip() != "").any() or \
             (s.get("h1_verdict", pd.Series(dtype=str)).astype(str).str.strip() != "").any()
    has_ai = (s["ai_verdict"].astype(str).str.strip() != "").any()
    source = a.source
    if source == "auto":
        source = "h1" if has_h1 else ("ai" if has_ai else "none")
    if source == "none":
        print("没有任何判定（h1_verdict / adjudicated / ai_verdict 都为空）。先跑 S3 或人工编码。")
        return

    s["code"] = s.apply(lambda r: pick_code(r, source), axis=1)
    s["is_ghost_strict"] = s.code.isin(GHOST_STRICT)
    s["is_ghost_sub"] = s.code.isin(GHOST_SUB)
    n_unv = int((s.code == "").sum() + s.code.isin(UNVERIFIABLE).sum())

    # 总体计数（只读数据集）
    cr = C.load_refs()
    d = cr[cr.done & cr.exists.notna()]
    pop = {
        "done_all": int(cr.done.sum()),
        "done_checkable": int(len(d)),
        "ghost_archived": int(((d.exists == 0) & d.archived).sum()),
        "ghost_proposed": int(((d.exists == 0) & (~d.archived)).sum()),
        "exists_checkable": int((d.exists == 1).sum()),
    }

    point = estimate(s, pop)

    # 聚类 bootstrap：重抽仓库
    rng = np.random.default_rng(C.SEED)
    repos = s.repo_name.unique()
    boot = []
    for _ in range(a.reps):
        pick = rng.choice(repos, size=len(repos), replace=True)
        idx = np.concatenate([np.where(s.repo_name == r)[0] for r in pick])
        bb = s.iloc[idx]
        try:
            boot.append(estimate(bb, pop))
        except Exception:                                   # noqa: BLE001
            continue
    def ci(key):
        v = np.array([b[key] for b in boot], float)
        v = v[~np.isnan(v)]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [None, None]

    # 编码者一致性（若有 h2）
    kappa = None
    h2 = s[s.h2_verdict.astype(str).str.strip() != ""]
    if len(h2) >= 2:
        a1 = h2.code.isin(GHOST_STRICT).to_numpy(int)
        a2 = h2.h2_verdict.isin(GHOST_STRICT).to_numpy(int)
        po = float((a1 == a2).mean())
        pe = float((a1.mean() * a2.mean()) + ((1 - a1.mean()) * (1 - a2.mean())))
        kappa = {"n": int(len(h2)), "agreement": po,
                 "kappa": (po - pe) / (1 - pe) if pe < 1 else None}

    dist = s[s.part == "ghost"].code.value_counts().to_dict()
    dist_all = s.code.value_counts().to_dict()

    res = {
        "tier": a.tier,
        "source": source,
        "n_total": int(len(s)),
        "n_ghost": int((s.part == "ghost").sum()),
        "n_exists": int((s.part == "exists").sum()),
        "n_repos": int(s.repo_name.nunique()),
        "n_unverifiable_or_blank": n_unv,
        "evidence_rejected": int((s.ai_evidence_valid == "0").sum()),
        "ghost_code_dist": dist,
        "code_dist_all": dist_all,
        "population": pop,
        "point": point,
        "ci95": {
            "ppv_overall": ci("ppv_overall"),
            "ppv_archived": ci("ppv_archived"),
            "ppv_proposed": ci("ppv_proposed"),
            "fn": ci("fn"),
            "corrected_rate_checkable": ci("corrected_rate_checkable"),
            "corrected_rate_alldone": ci("corrected_rate_alldone"),
        },
        "kappa": kappa,
        "reps_ok": len(boot),
    }

    # 实质性口径（只算 G1）
    ysub = s[s.part == "ghost"].is_ghost_sub.to_numpy(float)
    res["point"]["ppv_strict_only_G1"] = _wmean(ysub, s[s.part == "ghost"].weight.to_numpy(float))

    os.makedirs(C.RES, exist_ok=True)
    with open(os.path.join(C.RES, f"validation_{a.tier}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)

    print(json.dumps(res, ensure_ascii=False, indent=2))

    # 自动生成论文段落草稿
    p = point
    ci_rate = res["ci95"]["corrected_rate_checkable"]
    na = lambda x: "NA" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.1f}"  # noqa: E731
    txt = f"""### 自动生成的段落草稿（{a.tier} / source={source}）

> We hand-checked {res['n_ghost']} of the {pop['ghost_archived'] + pop['ghost_proposed']:,}
> flagged references, sampled within five strata of repository-level resolution rate.
> {na(p['ppv_overall'])}% are genuinely missing at the anchor commit
> (95% CI {na(res['ci95']['ppv_overall'][0])}--{na(res['ci95']['ppv_overall'][1])});
> among archived changes {na(p['ppv_archived'])}% versus {na(p['ppv_proposed'])}%
> among unarchived ones. Re-weighting, the ghost rate is
> {na(p['corrected_rate_checkable'])}% of checked references
> (95% CI {na(ci_rate[0])}--{na(ci_rate[1])}), not the automated 10.0%.

"""
    if source == "ai":
        txt += "\n> **注意：当前数字来自 AI 预检，未经人工裁决，不可写进论文。**\n"
    with open(os.path.join(C.RES, f"paper_paragraph_{a.tier}.md"), "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt)


if __name__ == "__main__":
    main()


