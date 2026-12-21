# -*- coding: utf-8 -*-
"""S6 汇总报告：把解析与判定的关键量算成一张表，供 FINDINGS.md 引用。"""
from __future__ import annotations

import json
import os

import pandas as pd

import common as C


def main() -> None:
    cr = C.load_refs()
    d = cr[cr.done & cr.exists.notna()]
    out = {}

    # ---- 总体与本仓口径
    out["population"] = {
        "done_all": int(cr.done.sum()),
        "done_checkable": int(len(d)),
        "ghost": int((d.exists == 0).sum()),
        "exists": int((d.exists == 1).sum()),
        "ghost_archived": int(((d.exists == 0) & d.archived).sum()),
        "ghost_proposed": int(((d.exists == 0) & (~d.archived)).sum()),
        "archived_ghost_rate": float((d[d.archived].exists == 0).mean()),
        "proposed_ghost_rate": float((d[~d.archived].exists == 0).mean()),
        "ghost_structural": {
            "bare": float((d[d.exists == 0].is_bare).mean()),
            "tech": float((d[d.exists == 0].is_tech).mean()),
            "glob": float((d[d.exists == 0].is_glob).mean()),
        },
    }

    # ---- 删除类任务占比
    tk = os.path.join(C.DATA, "ghost_task_kind.parquet")
    if os.path.isfile(tk):
        g = pd.read_parquet(tk)
        g = g[g.task_kind != "no_tasks_md"]
        out["deletion_tasks"] = {
            "n": int(len(g)),
            "delete_or_rename_share": float((g.task_kind == "delete_or_rename").mean()),
            "by_archived": {
                str(k): float((v.task_kind == "delete_or_rename").mean())
                for k, v in g.groupby("archived")
            },
        }

    # ---- 解析结果
    for tier in ("pilot", "main"):
        p = os.path.join(C.DATA, f"sample_{tier}.csv")
        rp = os.path.join(C.DATA, f"resolve_{tier}.csv")
        if not (os.path.isfile(p) and os.path.isfile(rp)):
            continue
        s = pd.read_csv(p, dtype=str).fillna("")
        r = pd.read_csv(rp, dtype=str).fillna("")
        m = s.merge(r[["sample_id", "status", "path_exists", "candidates", "tree_n"]],
                    on="sample_id", how="left")
        m["path_exists"] = pd.to_numeric(m.path_exists, errors="coerce")
        bad = m.status.isin(["clone_failed", "anchor_missing", "worker_error"]) | \
            m.status.astype(str).str.startswith(("clone_failed", "tree_failed"))
        ex = m[m.part == "exists"]
        gh = m[m.part == "ghost"]
        out[f"resolve_{tier}"] = {
            "n_refs": int(len(m)),
            "n_repos": int(m.repo_name.nunique()),
            "status": m.status.value_counts().to_dict(),
            "unverifiable": int(bad.sum()),
            "unverifiable_share": float(bad.mean()),
            "ghost_exact_missing": int((gh.path_exists == 0).sum()),
            "ghost_n": int(len(gh)),
            "exists_exact_present": int((ex.path_exists == 1).sum()),
            "exists_n": int(len(ex)),
            "exists_exact_agree": float((ex.path_exists == 1).mean()) if len(ex) else None,
            "ghost_with_candidates": int((gh.candidates.fillna("[]") != "[]").sum()),
        }

    # ---- 试点判定
    vp = os.path.join(C.RES, "validation_pilot.json")
    if os.path.isfile(vp):
        v = json.load(open(vp, encoding="utf-8"))
        out["pilot_scoring"] = {
            "source": v["source"],
            "n_ghost": v["n_ghost"],
            "ppv_weighted": v["point"]["ppv_overall"],
            "ppv_unweighted": v["point"]["ppv_overall_unw"],
            "ppv_archived_unw": v["point"]["ppv_archived_unw"],
            "ppv_proposed_unw": v["point"]["ppv_proposed_unw"],
            "fn_unweighted": v["point"]["fn_unw"],
            "fn_upper95_rule3": v["point"]["fn_upper95_rule3"],
            "corrected_rate_checkable": v["point"]["corrected_rate_checkable"],
            "ghost_code_dist": v["ghost_code_dist"],
            "evidence_rejected": v["evidence_rejected"],
        }

    os.makedirs(C.RES, exist_ok=True)
    p = os.path.join(C.RES, "findings_numbers.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"\n-> {p}")


if __name__ == "__main__":
    main()
