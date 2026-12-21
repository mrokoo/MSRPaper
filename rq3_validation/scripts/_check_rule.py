# -*- coding: utf-8 -*-
import pandas as pd

v = pd.read_csv(r"..\annotation\verdicts_pilot_rule.csv", dtype=str).fillna("")
s = pd.read_csv(r"..\data\sample_pilot.csv", dtype=str).fillna("")
print("sample 列:", [c for c in s.columns if c.startswith(("is_", "ai_", "final"))])
m = s.merge(v[["sample_id", "final_code", "ai_note"]], on="sample_id", how="left",
            suffixes=("_s", "_v"))
cols = ["sample_id", "part", "code_path", "is_glob", "is_tech", "final_code"]
print(m[cols].head(12).to_string(index=False))
for sid in ("S0024", "S0031"):
    r = m[m.sample_id == sid].iloc[0]
    note = r.get("ai_note_v") or r.get("ai_note") or r.get("ai_note_s")
    print(f"\n{sid}: path={r.code_path} is_glob={r.is_glob} is_tech={r.is_tech} "
          f"code={r.final_code} note={note}")
