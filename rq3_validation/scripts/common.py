# -*- coding: utf-8 -*-
"""RQ3 人工验证 —— 共享定义。

所有脚本只读 ../../data（数据集发布），只写 rq3_validation/ 内部。
不修改 out/results、paper/ 或任何既有产物。
"""
from __future__ import annotations

import os
import re

import numpy as np
import pandas as pd

SELF = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SELF)                 # rq3_validation/
PROJ = os.path.dirname(ROOT)                 # 复现/
DATASET = os.path.join(PROJ, "data")         # 只读
DATA = os.path.join(ROOT, "data")
REPOS = os.path.join(ROOT, "repos")
TRANS = os.path.join(ROOT, "transcripts")
ANN = os.path.join(ROOT, "annotation")
RES = os.path.join(ROOT, "results")
LOGS = os.path.join(ROOT, "logs")

for _d in (DATA, REPOS, TRANS, ANN, RES, LOGS):
    os.makedirs(_d, exist_ok=True)

SEED = 20261206

BAND_LABELS = ["0%", "(0,25%]", "(25,50%]", "(50,75%]", "(75,100%)"]
BAND_EDGES = [-1e-9, 1e-6, 0.25, 0.50, 0.75, 1.0]

ALLOC = {
    "pilot": {"m": [1, 1, 1, 1, 2], "k": 4, "exists_repos": 4, "exists_k": 5},
    # 0% 层是诊断核心（整仓从未解析成功），多抽仓库换精度；克隆便宜、人工贵
    "main":  {"m": [30, 10, 12, 16, 30], "k": 6, "exists_repos": 20, "exists_k": 5},
    # 修正版：仓库内 ICC 高达 0.75，同一仓库多抽几条几乎不增加有效样本量。
    # 改成「每个仓库只抽 1 条」，同样的标注量换来约 1.7 倍有效样本。
    "spread": {"m": [40, 20, 30, 60, 140], "k": 1, "exists_repos": 25, "exists_k": 1},
}

# ---------------------------------------------------------------- 引用分类
TECH_NAMES = {
    "next.js", "node.js", "chart.js", "three.js", "alpine.js", "commander.js", "xterm.js",
    "highlight.js", "llama.cpp", "vue.js", "react", "react-dom", "express", "angular", "d3",
    "jquery", "axios", "typescript", "javascript", "python", "node", "npm", "yarn", "pnpm",
    "bun", "deno", "docker", "kubernetes", "nginx", "redis", "postgres", "mongodb", "sqlite",
    "webpack", "vite", "babel", "eslint", "prettier", "jest", "vitest", "pytest", "flask",
    "django", "fastapi", "spring", "laravel", "rails", "dotnet", "gradle", "maven",
}
RE_EXT_ONLY = re.compile(r"^\.[a-z0-9]+(\.[a-z0-9]+)*$")
RE_GLOB_ONLY = re.compile(r"^[^/]*[*?{}\[\]][^/]*$")
RE_ANY_GLOB = re.compile(r"[*?{}\[\]]")
RE_BACKTICK = re.compile(r"`([^`]{2,120})`")


def is_tech(p: str) -> bool:
    s = str(p).strip().lower()
    return s in TECH_NAMES or bool(RE_EXT_ONLY.match(s)) or bool(RE_GLOB_ONLY.match(s))


def is_glob(p: str) -> bool:
    return bool(RE_ANY_GLOB.search(str(p)))


def load_refs() -> pd.DataFrame:
    """引用级主表 + 派生列。"""
    cr = pd.read_parquet(os.path.join(DATASET, "openspec_code_refs.parquet"),
                         columns=["id", "repo_name", "artifact_path", "code_path",
                                  "task_done", "anchor_sha", "exists_at_anchor"])
    cr["done"] = cr.task_done == 1
    cr["exists"] = cr.exists_at_anchor.where(cr.exists_at_anchor.isin([0, 1]))
    cr["ghost"] = cr.done & (cr.exists == 0)
    cr["change_dir"] = cr.artifact_path.str.rsplit("/", n=1).str[0]
    cr["depth"] = cr.code_path.str.count("/") + 1
    cr["is_bare"] = cr.depth == 1
    cr["is_tech"] = cr.code_path.map(is_tech)
    cr["is_glob"] = cr.code_path.map(is_glob)
    # 归档变更 = 已经走完 archive 步骤；未归档 = 还在 proposed 状态。
    # 两者 ghost 率差一倍（9.0% vs 17.7%），必须作为分层/后分层变量。
    cr["archived"] = cr.change_dir.str.contains("/archive/", regex=False)
    return cr


def repo_table(cr: pd.DataFrame) -> pd.DataFrame:
    """仓库级解析率：已勾选且可校验的引用里，被成功定位的比例。"""
    d = cr[cr.done & cr.exists.notna()]
    t = d.groupby("repo_name").agg(n_done_checked=("exists", "size"),
                                   n_resolved=("exists", "sum"))
    t["resolution_rate"] = t.n_resolved / t.n_done_checked
    return t


def population_stats(cr: pd.DataFrame) -> dict:
    g = cr[cr.ghost]
    return {
        "refs_total": int(len(cr)),
        "done": int(cr.done.sum()),
        "done_checkable": int((cr.done & cr.exists.notna()).sum()),
        "ghost": int(g.shape[0]),
        "exists_done": int((cr.done & (cr.exists == 1)).sum()),
        "ghost_repos": int(g.repo_name.nunique()),
        "ghost_bare_share": float(g.is_bare.mean()),
        "ghost_tech_share": float(g.is_tech.mean()),
        "ghost_glob_share": float(g.is_glob.mean()),
    }


def repo_slug(repo_name: str) -> str:
    return repo_name.replace("/", "__")


def keyword_tokens(task_text: str) -> list[str]:
    """从任务原文的反引号里抽可检索的标识符/路径。"""
    out = []
    for tok in RE_BACKTICK.findall(str(task_text)):
        tok = tok.strip()
        if len(tok) < 4 or " " in tok:
            continue
        if not re.search(r"[/._\-A-Za-z]", tok):
            continue
        out.append(tok)
    seen, uniq = set(), []
    for t in out:
        if t.lower() not in seen:
            seen.add(t.lower())
            uniq.append(t)
    return uniq[:12]


def basename(p: str) -> str:
    return str(p).rstrip("/").rsplit("/", 1)[-1]


def stem(p: str) -> str:
    b = basename(p)
    return b.rsplit(".", 1)[0] if "." in b else b
