# -*- coding: utf-8 -*-
"""S9 论文用正式抽样：2×5 分层、每仓仅抽 1 条。

为什么每仓只抽 1 条
    路径判定的仓库内 ICC(1)=0.752，deff=1+(m-1)·ICC。m=1 时 deff=1，
    同样的标注量能换来约 2.9 倍有效样本量。

分层
    (archived × 仓库解析率 5 档) = 10 个单元，按单元内 ghost 引用数比例分配。
    这样 archived / proposed 两个子总体都能给出独立区间，而不是被占比压死。

样本量
    ghost 400（每单元下限 8，保证小单元也能估计）
    exists 80（只用于估漏检率的 95% 上界；0 例时上界 = 3/n）

输出 data/sample_paper.csv / data/sample_paper_summary.json
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

import common as C

N_GHOST = 400
N_EXISTS = 80
FLOOR = 8
SEED = C.SEED


def allocate(sizes: dict, total: int, floor: int) -> dict:
    """按规模比例分配，带下限，余数按小数部分从大到小补给。"""
    cells = list(sizes)
    tot = sum(sizes.values())
    raw = {c: total * sizes[c] / tot for c in cells}
    out = {c: max(floor, int(np.floor(raw[c]))) for c in cells}
    short = total - sum(out.values())
    if short > 0:
        frac = sorted(cells, key=lambda c: (raw[c] - int(np.floor(raw[c]))), reverse=True)
        i = 0
        while short > 0:
            out[frac[i % len(frac)]] += 1
            short -= 1
            i += 1
    elif short < 0:
        # 超出则从「实际规模允许」的单元里回收，但不超过下限
        order = sorted(cells, key=lambda c: out[c], reverse=True)
        i = 0
        while short < 0:
            c = order[i % len(order)]
            if out[c] > floor:
                out[c] -= 1
                short += 1
            i += 1
            if i > 10000:
                break
    return out


def main() -> None:
    rng = np.random.default_rng(SEED)
    cr = C.load_refs()
    rep = C.repo_table(cr)

    g = cr[cr.ghost].merge(rep, left_on="repo_name", right_index=True, how="left")
    g["band"] = pd.cut(g.resolution_rate, bins=C.BAND_EDGES, labels=C.BAND_LABELS,
                       include_lowest=True)

    cells = g.groupby(["archived", "band"], observed=True).size().to_dict()
    sizes = {f"{int(a)}|{b}": int(n) for (a, b), n in cells.items() if n > 0}
    print("单元规模：")
    for k, v in sorted(sizes.items()):
        n_repo = g[(g.archived == (k.split("|")[0] == "1")) & (g.band == k.split("|")[1])].repo_name.nunique()
        print(f"  {k:16s} refs={v:6d}  repos={n_repo}")
    alloc = allocate(sizes, N_GHOST, FLOOR)
    print("\n分配：", alloc, " 合计", sum(alloc.values()))

    rows = []
    for key, m_h in alloc.items():
        a_str, band = key.split("|")
        a = a_str == "1"
        pool = g[(g.archived == a) & (g.band == band)]
        repos = pool.repo_name.unique()
        m = min(m_h, len(repos))
        if m == 0:
            continue
        chosen = rng.choice(repos, size=m, replace=False)
        for r in chosen:
            sub = pool[pool.repo_name == r]
            rows.append(sub.sample(n=1, random_state=int(rng.integers(1 << 31))).iloc[0])
    ghost_df = pd.DataFrame(rows)
    ghost_df["stratum"] = ghost_df.archived.map({True: "arch", False: "prop"}) + "|" + \
        pd.cut(ghost_df.resolution_rate, bins=C.BAND_EDGES, labels=C.BAND_LABELS,
               include_lowest=True).astype(str)
    ghost_df["part"] = "ghost"
    ghost_df["_w_repo"] = np.nan
    ghost_df["_repo_n_refs"] = np.nan
    ghost_df["_k_i"] = 1

    # 权重：单元内 N_h_refs / n_h（按引用数加权，不是按仓库数）
    w = {}
    for key, m_h in alloc.items():
        a_str, band = key.split("|")
        a = a_str == "1"
        pool = g[(g.archived == a) & (g.band == band)]
        repos = pool.repo_name.unique()
        m = min(m_h, len(repos))
        w[(a, band)] = len(pool) / m if m else np.nan
    ghost_df["weight"] = [
        w[(r.archived, pd.cut([r.resolution_rate], bins=C.BAND_EDGES,
                              labels=C.BAND_LABELS, include_lowest=True)[0])]
        for r in ghost_df.itertuples()
    ]

    # exists 桶：每仓 1 条
    e = cr[cr.done & (cr.exists == 1)].merge(rep, left_on="repo_name", right_index=True, how="left")
    repos_e = e.repo_name.unique()
    m_e = min(N_EXISTS, len(repos_e))
    pick_e = rng.choice(repos_e, size=m_e, replace=False)
    e_rows = [e[e.repo_name == r].sample(n=1, random_state=int(rng.integers(1 << 31))).iloc[0]
              for r in pick_e]
    e_df = pd.DataFrame(e_rows)
    e_df["stratum"] = "exists"
    e_df["part"] = "exists"
    e_df["_w_repo"] = len(repos_e) / m_e
    e_df["_repo_n_refs"] = 1
    e_df["_k_i"] = 1
    e_df["weight"] = len(repos_e) / m_e * (e_df._repo_n_refs / e_df._k_i)

    df = pd.concat([ghost_df, e_df], ignore_index=True)

    # 任务原文
    need = sorted({cd + "/tasks.md" for cd in df.change_dir})
    art = pd.read_parquet(os.path.join(C.DATASET, "openspec_artifact_files.parquet"),
                          columns=["file_path", "kind", "content"],
                          filters=[("file_path", "in", need)])
    art = art[art.kind.str.lower() == "tasks.md"]
    content = dict(zip(art.file_path, art.content))
    texts = []
    for r in df.itertuples():
        txt = content.get(r.change_dir + "/tasks.md")
        if not isinstance(txt, str):
            texts.append("")
            continue
        lines = txt.splitlines()
        hit = [x.strip() for x in lines if r.code_path in x]
        if not hit:
            b = C.basename(r.code_path)
            hit = [x.strip() for x in lines if b and b in x]
        texts.append(" || ".join(hit[:2])[:400])
    df["task_text"] = texts

    df = df.sort_values(["part", "stratum", "repo_name"]).reset_index(drop=True)
    df.insert(0, "sample_id", [f"P{i:04d}" for i in range(1, len(df) + 1)])
    for c in ["ai_verdict", "ai_evidence_path", "ai_evidence_quote", "ai_evidence_valid",
              "ai_note", "rule_code", "h1_verdict", "h1_note", "h2_verdict",
              "adjudicated", "adjudication_note"]:
        df[c] = ""

    keep = ["sample_id", "part", "stratum", "repo_name", "change_dir", "code_path",
            "depth", "is_bare", "is_tech", "is_glob", "archived", "anchor_sha",
            "N_h_repos", "m_h", "n_done_checked", "n_resolved", "resolution_rate",
            "_repo_n_refs", "_k_i", "weight", "task_text"] + \
           ["ai_verdict", "ai_evidence_path", "ai_evidence_quote", "ai_evidence_valid",
            "ai_note", "rule_code", "h1_verdict", "h1_note", "h2_verdict",
            "adjudicated", "adjudication_note", "id"]
    for c in keep:
        if c not in df.columns:
            df[c] = ""
    df = df[keep]
    df.to_csv(os.path.join(C.DATA, "sample_paper.csv"), index=False, encoding="utf-8-sig")

    summary = {
        "tier": "paper", "seed": SEED,
        "n_refs": int(len(df)), "n_repos": int(df.repo_name.nunique()),
        "n_ghost": int((df.part == "ghost").sum()),
        "n_exists": int((df.part == "exists").sum()),
        "alloc": alloc, "cell_sizes": sizes,
        "population": C.population_stats(cr),
    }
    with open(os.path.join(C.DATA, "sample_paper_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\n-> sample_paper.csv  引用 {len(df)} / 仓库 {df.repo_name.nunique()}")
    print(f"   ghost {summary['n_ghost']} / exists {summary['n_exists']}")


if __name__ == "__main__":
    main()
