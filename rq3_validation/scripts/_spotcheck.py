# -*- coding: utf-8 -*-
import os
import subprocess

import pandas as pd

s = pd.read_csv(r"rq3_validation\data\sample_pilot.csv").fillna("")
for repo, pat in [("Jonatan1014/gestion-entrevistas", "Report"),
                  ("yoyo930021/jetpaper", "build"),
                  ("amolenk/Admitto", "Cancellation")]:
    sha = s[s.repo_name == repo].anchor_sha.iloc[0]
    d = os.path.join("rq3_validation", "repos", repo.replace("/", "__"))
    p = subprocess.run(["git", "ls-tree", "-r", "--name-only", sha], cwd=d,
                       capture_output=True, timeout=120)
    files = p.stdout.decode("utf-8", "replace").splitlines()
    print("===", repo, "anchor", sha[:8], "files", len(files))
    hits = [f for f in files if pat.lower() in f.lower()]
    print("  matches", pat, ":", len(hits), hits[:8])
    print("  sample:", files[:6])
