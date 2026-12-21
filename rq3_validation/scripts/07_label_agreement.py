# -*- coding: utf-8 -*-
"""核对：我的独立复算与发布标签 `exists_at_anchor` / `resolved_path` 的一致性。

发现的解析规则
    发布方 = 先试精确路径，失败则按「文件名/后缀」在整棵树里兜底。
    resolved_path 记录兜底后命中的真实路径（兜底失败则为空）。

因此 exists_at_anchor 与「精确路径是否存在」不是同一个量：
    exists=1 且 resolved_path == code_path  → 精确存在
    exists=1 且 resolved_path != code_path  → 精确缺失，靠兜底命中
    exists=0 且 resolved_path == ""         → 精确缺失，兜底也没命中
"""
from __future__ import annotations

import json
import os

import pandas as pd

import common as C

cr = pd.read_parquet(os.path.join(C.DATASET, "openspec_code_refs.parquet"),
                     columns=["id", "repo_name", "code_path", "task_done",
                              "anchor_sha", "exists_at_anchor", "resolved_path"])
cr["id"] = pd.to_numeric(cr.id, errors="coerce")
cr["resolved_path"] = cr.resolved_path.fillna("")
cr["code_path"] = cr.code_path.fillna("")

out = {}
for tier in ("pilot", "main"):
    p = os.path.join(C.DATA, f"sample_{tier}.csv")
    rp = os.path.join(C.DATA, f"resolve_{tier}.csv")
    if not (os.path.isfile(p) and os.path.isfile(rp)):
        continue
    s = pd.read_csv(p, dtype=str).fillna("")
    r = pd.read_csv(rp, dtype=str).fillna("")
    s["id"] = pd.to_numeric(s.id, errors="coerce")
    m = s.merge(cr, on="id", how="left", suffixes=("", "_pub"))
    m = m.merge(r[["sample_id", "status", "path_exists"]], on="sample_id", how="left")
    m["path_exists"] = pd.to_numeric(m.path_exists, errors="coerce")
    ok = m[m.status.isin(["missing", "path_exists"])].copy()

    ok["same"] = ok.resolved_path == ok.code_path
    ok["fuzzy"] = (ok.exists_at_anchor == 1) & (~ok.same)
    ok["exact_present"] = ok.path_exists == 1

    g = ok[ok.part == "ghost"]
    e = ok[ok.part == "exists"]

    rec = {
        "n_recheckable": int(len(ok)),
        "n_excluded_unreachable": int(len(m) - len(ok)),
        "ghost": {
            "n": int(len(g)),
            "published_resolved_empty": int((g.resolved_path == "").sum()),
            "exact_absent": int((~g.exact_present).sum()),
            "both_empty_and_absent": int(((g.resolved_path == "") & (~g.exact_present)).sum()),
        },
        "exists": {
            "n": int(len(e)),
            "resolved_equals_code_path": int(e.same.sum()),
            "resolved_other_path": int(e.fuzzy.sum()),
            "resolved_empty_but_exists1": int(((e.resolved_path == "") & (e.exists_at_anchor == 1)).sum()),
            "exact_present": int(e.exact_present.sum()),
            # 三个口径的一致性
            "agree_when_resolved_equals": int((e.same & e.exact_present).sum()),
            "agree_when_resolved_other": int((e.fuzzy & (~e.exact_present)).sum()),
        },
    }
    total_agree = (rec["ghost"]["both_empty_and_absent"] +
                   rec["exists"]["agree_when_resolved_equals"] +
                   rec["exists"]["agree_when_resolved_other"])
    rec["rule_reproduced_n"] = int(total_agree)
    rec["rule_reproduced_share"] = round(total_agree / len(ok), 4)
    out[tier] = rec

    print(f"\n{'='*68}\n[{tier}] 可复算 {len(ok)} / {len(m)} 条")
    print(f"  ghost: n={rec['ghost']['n']}  发布 resolved 空={rec['ghost']['published_resolved_empty']}  "
          f"精确缺失={rec['ghost']['exact_absent']}  两者同时成立={rec['ghost']['both_empty_and_absent']}")
    print(f"  exists: n={rec['exists']['n']}")
    print(f"    resolved==code_path : {rec['exists']['resolved_equals_code_path']}  "
          f"(其中精确存在 {rec['exists']['agree_when_resolved_equals']})")
    print(f"    resolved==别的路径  : {rec['exists']['resolved_other_path']}  "
          f"(其中精确缺失 {rec['exists']['agree_when_resolved_other']})")
    print(f"    exists=1 但 resolved 为空: {rec['exists']['resolved_empty_but_exists1']}")
    print(f"  规则复现: {total_agree}/{len(ok)} = {rec['rule_reproduced_share']*100:.1f}%")

os.makedirs(C.RES, exist_ok=True)
p = os.path.join(C.RES, "label_agreement.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(f"\n-> {p}")
