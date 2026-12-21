# -*- coding: utf-8 -*-
"""S11 合并判定：规则判定 + 人工/模型判读 → sample_<tier>.csv 的 final_code。

用法
    python 11_apply_verdicts.py --tier paper

读取
    annotation/verdicts_<tier>_rule.csv    规则判定（10_judge_rules.py 产出）
    annotation/verdicts_<tier>_manual.csv  待读部分的判定（人工填写，可选）
写入
    data/sample_<tier>.csv 的 final_code / ai_note 列
"""
from __future__ import annotations

import argparse
import os

import pandas as pd

import common as C

VALID = {"G1", "G2", "G4", "G5", "G6", "G7", "G8", "G9",
         "E1", "E2", "E3", "E4"}
REV = {"G1": "not_found", "G2": "implemented_elsewhere", "G4": "implemented_elsewhere",
       "G5": "not_a_path", "G6": "implemented_later", "G7": "unverifiable",
       "G8": "deletion_task", "G9": "glob_expands",
       "E1": "implemented_here", "E2": "stub_only", "E3": "unrelated_existing",
       "E4": "unverifiable"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="paper")
    a = ap.parse_args()

    parts = []
    for name in (f"verdicts_{a.tier}_rule.csv", f"verdicts_{a.tier}_manual.csv"):
        p = os.path.join(C.ANN, name)
        if os.path.isfile(p):
            d = pd.read_csv(p, dtype=str).fillna("")
            parts.append(d)
            print(f"  读入 {name}: {len(d)} 条")
    if not parts:
        print("没有可合并的判定文件")
        return

    v = pd.concat(parts, ignore_index=True)
    v["final_code"] = v["final_code"].str.strip().str.upper()
    bad = ~v.final_code.isin(VALID)
    if bad.any():
        print("  !! 非法判定码：")
        print(v[bad].to_string(index=False))
        v = v[~bad]

    # manual 覆盖 rule（同名 sample_id 以后读入的为准）
    v = v.drop_duplicates(subset=["sample_id"], keep="last")

    s = pd.read_csv(os.path.join(C.DATA, f"sample_{a.tier}.csv"), dtype=str).fillna("")
    m = s.merge(v[["sample_id", "final_code", "ai_note"]], on="sample_id", how="left",
                suffixes=("", "_v"))
    if "ai_note_v" in m.columns:
        m["ai_note"] = m["ai_note_v"].where(m["ai_note_v"] != "", m.get("ai_note", ""))
        m = m.drop(columns=["ai_note_v"])
    m["final_code"] = m["final_code"].fillna("")
    m["ai_verdict"] = m["final_code"].map(REV).fillna(m.get("ai_verdict", ""))
    m = m.drop_duplicates(subset=["sample_id"], keep="first")
    m.to_csv(os.path.join(C.DATA, f"sample_{a.tier}.csv"), index=False, encoding="utf-8-sig")

    got = (m.final_code != "").sum()
    print(f"\n[{a.tier}] 覆盖 {got}/{len(m)} 条 "
          f"({got/max(len(m),1)*100:.1f}%)")
    print(m[m.final_code != ""].groupby(["part", "final_code"]).size().to_string())
    miss = m[m.final_code == ""]
    if len(miss):
        print(f"\n未判定 {len(miss)} 条：")
        print(miss[["sample_id", "part", "repo_name", "code_path"]].head(20).to_string(index=False))


if __name__ == "__main__":
    main()
