# -*- coding: utf-8 -*-
"""19_ledger.py —— 汇总各模块结果，与报告目标值对账。

输出：
    out/results/ledger.json        逐条对账结果
    out/reproduction_ledger.csv    可导入表格
    out/results/ledger_summary.json 汇总（match/near/diverge/missing）
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RES, OUT, log
from targets import TARGETS

MODULES = ["labels", "lifecycle", "batch", "binding", "accretion", "depth", "pr", "structure", "constructs"]


def resolve(d, path):
    cur = d
    for p in path.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return None, False
        cur = cur[p]
    return cur, True


def load_results():
    out = {}
    for mod in MODULES:
        fp = os.path.join(RES, mod + ".json")
        if not os.path.exists(fp):
            out[mod] = None
            continue
        with open(fp, encoding="utf-8") as f:
            d = json.load(f)
        out[mod] = d.get("metrics", d if mod == "constructs" else {})
    return out


def num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    return None


def compare(target, kind, tol, got):
    """返回 (status, diff_text)。"""
    if got is None:
        return "missing", ""
    if kind == "bool":
        return ("match" if bool(got) == bool(target) else "diverge"), str(got)
    if kind == "json":
        # 递归比较字典叶子
        if isinstance(target, list) and isinstance(got, list):
            worst = "match"
            details = []
            rank = {"match": 0, "near": 1, "diverge": 2, "missing": 3}
            for i, (tv, gv) in enumerate(zip(target, got)):
                st, dt = compare(tv, "num", tol, gv)
                if rank[st] > rank[worst]:
                    worst = st
                details.append(f"[{i}]={gv}")
            return worst, "; ".join(details)
        if not isinstance(target, dict) or not isinstance(got, dict):
            return "diverge", str(got)
        worst = "match"
        details = []
        rank = {"match": 0, "near": 1, "diverge": 2, "missing": 3}
        for k, tv in target.items():
            gv = got.get(k)
            if isinstance(tv, dict):
                st, dt = compare(tv, "json", tol, gv)
            elif isinstance(tv, list):
                st, dt = compare(tv, "json", tol, gv)
            elif isinstance(tv, bool):
                st, dt = compare(tv, "bool", 0, gv)
            else:
                st, dt = compare(tv, "num", tol, gv)
            if rank[st] > rank[worst]:
                worst = st
            details.append(f"{k}={gv}")
        return worst, "; ".join(details)
    tv, gv = num(target), num(got)
    if tv is None or gv is None:
        return "diverge", str(got)
    diff = abs(gv - tv)
    if kind in ("prop", "corr"):
        rel = diff
        if diff <= tol:
            st = "match"
        elif diff <= 2.5 * tol:
            st = "near"
        else:
            st = "diverge"
    else:
        rel = diff / abs(tv) if tv != 0 else (0 if diff == 0 else 1)
        if (kind == "count" and diff == 0) or rel <= tol:
            st = "match"
        elif rel <= max(0.02, 2.5 * tol):
            st = "near"
        else:
            st = "diverge"
    return st, f"{gv:.6g} vs {tv:.6g} (Δ={gv - tv:+.6g})"


def main():
    res = load_results()
    rows = []
    for mod, tgt in TARGETS.items():
        metrics = res.get(mod)
        for key, (tv, kind, tol, src) in tgt.items():
            got, ok = resolve(metrics, key) if metrics else (None, False)
            st, detail = compare(tv, kind, tol, got if ok else None)
            rows.append({
                "module": mod, "metric": key, "target": tv, "computed": got,
                "kind": kind, "tol": tol, "status": st, "detail": detail, "source": src,
            })

    # 汇总
    summary = {"total": len(rows), "by_status": {}, "by_module": {}}
    for r in rows:
        summary["by_status"][r["status"]] = summary["by_status"].get(r["status"], 0) + 1
        m = summary["by_module"].setdefault(r["module"], {"match": 0, "near": 0, "diverge": 0, "missing": 0, "total": 0})
        m[r["status"]] += 1
        m["total"] += 1
    valid = summary["total"] - summary["by_status"].get("missing", 0)
    summary["pass_rate"] = round((summary["by_status"].get("match", 0) + 0.5 * summary["by_status"].get("near", 0)) / valid, 4) if valid else None

    with open(os.path.join(RES, "ledger.json"), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "summary": summary}, f, ensure_ascii=False, indent=2, default=str)
    with open(os.path.join(RES, "ledger_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=str)
    with open(os.path.join(OUT, "reproduction_ledger.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    log("ledger:", summary)
    for mod, m in summary["by_module"].items():
        print(f"  {mod:12s} match={m['match']:3d} near={m['near']:3d} diverge={m['diverge']:3d} missing={m['missing']:3d}")


if __name__ == "__main__":
    main()
