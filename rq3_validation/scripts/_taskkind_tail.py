# -*- coding: utf-8 -*-
"""抽样表与任务类型合并统计（读已生成的 ghost_task_kind.parquet）。"""
import os

import pandas as pd

import common as C

g = pd.read_parquet(os.path.join(C.DATA, "ghost_task_kind.parquet"))
g["id"] = pd.to_numeric(g["id"], errors="coerce").astype("Int64")

for tier in ("pilot", "main"):
    p = os.path.join(C.DATA, f"sample_{tier}.csv")
    if not os.path.isfile(p):
        continue
    s = pd.read_csv(p, dtype=str).fillna("")
    s["id"] = pd.to_numeric(s["id"], errors="coerce").astype("Int64")
    m = s.merge(g[["id", "task_kind"]], on="id", how="left")
    gm = m[m.part == "ghost"]
    print(f"[{tier}] ghost {len(gm)} 条 -> {gm.task_kind.fillna('unknown').value_counts().to_dict()}")

g2 = g[g.task_kind != "no_tasks_md"]
print("\n全量：")
print(f"  可取到任务原文 {len(g2):,} 条")
print(f"  删除/重命名/移动/抽取类 {int((g2.task_kind=='delete_or_rename').sum()):,} "
      f"= {(g2.task_kind=='delete_or_rename').mean()*100:.1f}%")
print(f"  其余 {(g2.task_kind=='other').mean()*100:.1f}%")
