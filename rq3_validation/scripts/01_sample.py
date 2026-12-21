# -*- coding: utf-8 -*-
"""S1 抽样：两侧、分层、两阶段整群。

输出 data/sample_<tier>.csv 与 data/sample_<tier>_summary.json
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

import common as C


def sample_within(df: pd.DataFrame, rng, repos: list[str], k: int,
                  w_repo: dict[str, float]) -> pd.DataFrame:
    rows = []
    for repo in repos:
        sub = df[df.repo_name == repo]
        n_i = len(sub)
        k_i = min(k, n_i)
        picked = sub.sample(n=k_i, random_state=int(rng.integers(1 << 31)))
        for _, r in picked.iterrows():
            d = r.to_dict()
            d["_repo_n_refs"] = n_i
            d["_k_i"] = k_i
            d["_w_repo"] = w_repo[repo]
            rows.append(d)
    return pd.DataFrame(rows)


def task_text_for(df: pd.DataFrame) -> dict:
    need = sorted({cd + "/tasks.md" for cd in df.change_dir})
    art = pd.read_parquet(os.path.join(C.DATASET, "openspec_artifact_files.parquet"),
                          columns=["repo_name", "file_path", "kind", "content"],
                          filters=[("file_path", "in", need)])
    art = art[art.kind.str.lower() == "tasks.md"]
    content = dict(zip(art.file_path, art.content))

    out = {}
    for _, r in df.iterrows():
        txt = content.get(r.change_dir + "/tasks.md")
        if not isinstance(txt, str):
            out[r.id] = ""
            continue
        lines = txt.splitlines()
        cp = r.code_path
        hit = [ln.strip() for ln in lines if cp in ln]
        if not hit:
            b = C.basename(cp)
            hit = [ln.strip() for ln in lines if b and b in ln]
        out[r.id] = " || ".join(hit[:2])[:400]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["pilot", "main", "spread"], default="pilot")
    ap.add_argument("--seed", type=int, default=C.SEED)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    cr = C.load_refs()
    rep = C.repo_table(cr)
    cfg = C.ALLOC[a.tier]

    # ---- ghost 桶
    g = cr[cr.ghost].merge(rep, left_on="repo_name", right_index=True, how="left")
    g["band"] = pd.cut(g.resolution_rate, bins=C.BAND_EDGES, labels=C.BAND_LABELS,
                       include_lowest=True)

    parts, strata = [], []
    for lab, m in zip(C.BAND_LABELS, cfg["m"]):
        pool = g[g.band == lab]
        repos_all = pool.repo_name.unique()
        N_h = len(repos_all)
        m_h = int(min(m, N_h))
        if m_h == 0:
            continue
        chosen = rng.choice(repos_all, size=m_h, replace=False).tolist()
        part = sample_within(pool, rng, chosen, cfg["k"], {r: N_h / m_h for r in chosen})
        part["stratum"] = lab
        part["N_h_repos"] = N_h
        part["m_h"] = m_h
        part["part"] = "ghost"
        parts.append(part)
        strata.append({"stratum": lab, "N_repos": int(N_h), "m_repos": int(m_h),
                       "ghost_refs_in_stratum": int(len(pool)),
                       "sampled_refs": int(len(part))})

    # ---- exists 桶
    e = cr[cr.done & (cr.exists == 1)].merge(rep, left_on="repo_name", right_index=True, how="left")
    repos_e = e.repo_name.unique()
    M = len(repos_e)
    m_e = int(min(cfg["exists_repos"], M))
    chosen_e = rng.choice(repos_e, size=m_e, replace=False).tolist()
    part_e = sample_within(e, rng, chosen_e, cfg["exists_k"], {r: M / m_e for r in chosen_e})
    part_e["stratum"] = "exists"
    part_e["N_h_repos"] = M
    part_e["m_h"] = m_e
    part_e["part"] = "exists"

    df = pd.concat(parts + [part_e], ignore_index=True)
    df["weight"] = df["_w_repo"] * (df["_repo_n_refs"] / df["_k_i"])
    df["task_text"] = df["id"].map(task_text_for(df)).fillna("")

    df = df.sort_values(["part", "stratum", "repo_name", "code_path"]).reset_index(drop=True)
    df.insert(0, "sample_id", [f"S{i:04d}" for i in range(1, len(df) + 1)])

    # 人工/AI 填写列
    cols = {
        "ai_verdict": "", "ai_evidence_path": "", "ai_evidence_quote": "",
        "ai_evidence_valid": "", "ai_note": "",
        "h1_verdict": "", "h1_note": "",
        "h2_verdict": "", "h2_note": "",
        "adjudicated": "", "adjudication_note": "",
    }
    for c, v in cols.items():
        df[c] = v

    keep = ["sample_id", "part", "stratum", "repo_name", "change_dir", "code_path",
            "depth", "is_bare", "is_tech", "is_glob", "archived", "anchor_sha",
            "N_h_repos", "m_h",
            "n_done_checked", "n_resolved", "resolution_rate", "_repo_n_refs", "_k_i",
            "weight", "task_text"] + list(cols) + ["id"]
    df = df[[c for c in keep if c in df.columns]]

    p_csv = os.path.join(C.DATA, f"sample_{a.tier}.csv")
    df.to_csv(p_csv, index=False, encoding="utf-8-sig")

    summary = {
        "tier": a.tier, "seed": a.seed,
        "n_refs": int(len(df)),
        "n_repos": int(df.repo_name.nunique()),
        "n_ghost": int((df.part == "ghost").sum()),
        "n_exists": int((df.part == "exists").sum()),
        "strata": strata,
        "exists_stratum": {"N_repos": int(M), "m_repos": int(m_e)},
        "weight_sum": float(df.weight.sum()),
        "population": C.population_stats(cr),
    }
    with open(os.path.join(C.DATA, f"sample_{a.tier}_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps({k: v for k, v in summary.items() if k != "population"},
                     ensure_ascii=False, indent=2))
    print(f"\n-> {p_csv}")
    print(f"   clone 次数 = 去重仓库 {summary['n_repos']}；引用 {summary['n_refs']} 条")


if __name__ == "__main__":
    main()

