# -*- coding: utf-8 -*-
"""演示：三种仪器分别回答什么问题，以及在真实样本上长什么样。

    仪器1  git 树   —— 路径在不在（不看内容）
    仪器2  git show —— 文件里是不是真实现了（看代码）
    仪器3  tasks.md —— 任务本身是不是「删除该文件」（看自然语言）
"""
import os
import subprocess

import pandas as pd

import common as C


def sh(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def demo(tier, sid):
    s = pd.read_csv(os.path.join(C.DATA, f"sample_{tier}.csv"), dtype=str).fillna("")
    r = pd.read_csv(os.path.join(C.DATA, f"resolve_{tier}.csv"), dtype=str).fillna("").set_index("sample_id")
    if sid not in r.index:
        print(f"{sid} 不在 {tier} 样本里")
        return
    row, rs = s[s.sample_id == sid].iloc[0], r.loc[sid]
    repo, sha, cp = row.repo_name, row.anchor_sha, row.code_path
    d = os.path.join(C.REPOS, C.repo_slug(repo))

    print(f"\n{'='*76}")
    print(f"{sid} [{tier}/{row.part}]  {repo} @{sha[:10]}")
    print(f"  引用路径 : {cp}")
    print(f"  任务原文 : {str(row.task_text)[:135]}")

    # ---- 仪器3：任务原文（决定这条该不该用路径判断）
    tt = str(row.task_text).lower()
    verbs = [v for v in ("delete", "remove", "rename", "move", "删除", "移除", "重命名") if v in tt]
    print(f"\n  [仪器3 任务原文] 删除/重命名动词: {verbs if verbs else '无'}")

    # ---- 仪器1：精确路径
    rc_exact, _ = sh(["git", "cat-file", "-e", f"{sha}:{cp}"], d)
    print(f"\n  [仪器1 精确] git cat-file -e {sha[:8]}:{cp}")
    print(f"               -> exit={rc_exact}  {'存在' if rc_exact == 0 else '不存在'}")

    # ---- 仪器1b：整树同名兜底
    rc_tree, so = sh(["git", "ls-tree", "-r", "--name-only", sha], d)
    base = os.path.basename(cp)
    hits = [x for x in so.splitlines() if os.path.basename(x) == base] if rc_tree == 0 else []
    print(f"  [仪器1 兜底] git ls-tree -r {sha[:8]} | 同名 '{base}'")
    print(f"               -> 命中 {len(hits)} 个: {hits[:3]}")

    # ---- 仪器2：读代码
    target = cp if rc_exact == 0 else (hits[0] if hits else None)
    if target:
        rc_show, so2 = sh(["git", "show", f"{sha}:{target}"], d)
        print(f"\n  [仪器2 代码] git show {sha[:8]}:{target} | head -7")
        if rc_show == 0:
            for ln in so2.splitlines()[:7]:
                print("               | " + ln[:94])
        else:
            print("               -> 读取失败")
    else:
        print("\n  [仪器2 代码] 无目标文件可读 —— 这就是「真的没有」")


demo("main", "S0006")     # 路径存在 → 读代码确认是真实实现
demo("pilot", "S0027")    # 删除类任务 → 不存在的正确性由任务原文决定
demo("main", "S0001")     # 裸文件名 → 精确路径不存在，但同名文件在子目录
