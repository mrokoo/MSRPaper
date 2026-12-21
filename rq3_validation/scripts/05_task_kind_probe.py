# -*- coding: utf-8 -*-
"""全量探针：ghost 引用里有多少来自「删除/重命名/移动」类任务。

这类任务的目标文件在锚点上本就不该存在（或已改名），
自动标签会把它们全部误判为 ghost。
"""
import os
import re

import pandas as pd

import common as C

EN = re.compile(r"\b(delete|remove|rename|move|drop|deprecate|relocate|extract)\b", re.I)
ZH = re.compile(r"(删除|移除|重命名|改名|迁移|移动|移除该|删掉)")
PATHS = re.compile(r"[`]([^`]{2,160})[`]")


def main() -> None:
    cr = C.load_refs()
    g = cr[cr.ghost][["id", "repo_name", "change_dir", "code_path", "task_done",
                      "archived"]].copy()
    print("ghost refs:", len(g), " change dirs:", g.change_dir.nunique())

    need = sorted({cd + "/tasks.md" for cd in g.change_dir.unique()})
    print("需要读取的 tasks.md:", len(need))

    art = pd.read_parquet(os.path.join(C.DATASET, "openspec_artifact_files.parquet"),
                          columns=["file_path", "kind", "content"],
                          filters=[("kind", "==", "tasks.md")])
    print("tasks.md 总数:", len(art))
    content = dict(zip(art.file_path, art.content))
    del art

    dirs = {}
    for ln in content.values():
        pass
    for cd in g.change_dir.unique():
        txt = content.get(cd + "/tasks.md")
        if isinstance(txt, str):
            dirs[cd] = txt.splitlines()
    print("覆盖到的 change dirs:", len(dirs), "/", g.change_dir.nunique())

    rows = []
    for cd, grp in g.groupby("change_dir"):
        lines = dirs.get(cd)
        if not lines:
            rows.append((grp.index, "no_tasks_md"))
            continue
        for idx, r in grp.iterrows():
            cp = str(r.code_path)
            base = C.basename(cp)
            hit = [ln for ln in lines if cp in ln] or \
                  ([ln for ln in lines if base and base in ln] if base else [])
            if not hit:
                rows.append(([idx], "line_not_found"))
                continue
            ln = hit[0]
            verb = "delete_or_rename" if (EN.search(ln) or ZH.search(ln)) else "other"
            rows.append(([idx], verb))

    kind = {}
    for idxs, k in rows:
        for i in idxs:
            kind[i] = k
    g["task_kind"] = g.index.map(kind)

    print("\n=== ghost 引用的任务类型 ===")
    print(g.task_kind.value_counts().to_string())
    tot = int((g.task_kind != "no_tasks_md").sum())
    dr = int((g.task_kind == "delete_or_rename").sum())
    print(f"\n在能取到任务原文的 {tot:,} 条里，删除/重命名/移动/抽取类占 {dr:,} "
          f"= {dr/tot*100:.1f}%")

    print("\n=== 按 archived 分层 ===")
    t = g[g.task_kind != "no_tasks_md"].groupby(["archived", "task_kind"]).size().unstack(fill_value=0)
    print(t.to_string())
    for a in (True, False):
        sub = g[(g.archived == a) & (g.task_kind != "no_tasks_md")]
        if len(sub):
            print(f"  archived={a}: {len(sub):,} 条, 删除类占 {(sub.task_kind=='delete_or_rename').mean()*100:.1f}%")

    out = os.path.join(C.DATA, "ghost_task_kind.parquet")
    g.to_parquet(out, index=False)
    print(f"\n-> {out}")

    print("\n=== 抽样表里命中删除类的比例 ===")
    for tier in ("pilot", "main"):
        p = os.path.join(C.DATA, f"sample_{tier}.csv")
        if not os.path.isfile(p):
            continue
        s = pd.read_csv(p, dtype=str).fillna("")
        m = s.merge(g[["id", "task_kind"]], on="id", how="left")
        gm = m[m.part == "ghost"]
        print(f"  [{tier}] ghost {len(gm)} 条: "
              f"{gm.task_kind.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
