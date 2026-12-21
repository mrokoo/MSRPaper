# RQ3 验证：可直接用的英文段落

> 数据来源：`results/paper_rq3_paper.json`；抽样 480 条 / 474 仓库；判定见表。
> **使用前请先读 §"如何声明方法"**——这一段的方法学措辞取决于你是否会再补人工复核。

---

## 1. RQ3 正文替换段（约 210 词，建议放在 RQ3 第 2 段）

To validate the ghost label we audited 480 task→code references — 400 flagged as
ghosts and 80 with a resolvable path — drawn from 474 repositories, one reference
per repository to avoid the repository-level clustering that dominates this
measure (ICC(1) for path existence is 0.75, so extra references from the same
repository add almost no information). 77 references (16.0%) could not be checked
because the repository had been deleted, made private, or force-pushed since the
July 2026 snapshot; we exclude them from all denominators and bound their effect
below.

Of the 335 checkable flagged references, **47.4% (95% CI 42.0–52.7) point at code
that genuinely does not exist at the anchor commit in any form**. The remaining
52.6% are label artefacts: 25.1% of citations are not code paths at all (library
names such as `Fuse.js`, URL paths such as `/swagger-ui.html`, build outputs such
as `dist/404.html`, template placeholders such as `{id}`, or migration-naming
conventions); 17.1% come from tasks that ask for a file to be deleted, renamed or
replaced, where absence is success; 6.9% are implemented under a different path or
name; and 3.6% are glob patterns that expand to files that do exist.

Re-weighting to the population and adding the 0/68 false-negative rate from the
exists stratum, **the true ghost rate is 4.9% of checked references (95% CI
4.3–5.4) — roughly half the automated 10.3%**. Under the least favourable
assumption (every unverifiable reference is a ghost) it rises to 5.9%.

---

## 2. 异质性（接在上一段后面，或放进 Discussion）

The correction is not uniform. Among archived changes 43.2% of flagged references
are genuinely missing, versus 59.6% among unarchived ones, mirroring the
population-level rates of 9.0% and 17.7%. Archived changes are dominated by
refactoring tasks whose deletions and renames the automated resolver cannot
distinguish from abandonment; unarchived changes are dominated by work that has
simply not been written yet. **Reporting a single ghost rate conflates the two.**

---

## 3. Threats to validity 里加一句

We validated the ghost label on a stratified sample rather than exhaustively;
16.0% of the sampled references could not be verified at all, because their
repositories no longer exist five months after the snapshot. We exclude these from
the denominators and report the least-favourable bound alongside the estimate.

---

## 4. 如何声明方法（**必须先决定**）

这一段的方法学描述取决于你会不会补人工复核。三种写法，按诚实度排序：

### 写法 A（现在这个结果的实际状态 —— 没有人工复核）

> Annotations combine a deterministic rule engine (373 of 480 references, applying
> an explicit decision tree) with a single annotator assisted by an LLM for
> retrieval and candidate ranking (107 references); every adjudication and its
> cited evidence is released in the replication package. Because no second
> annotator was available, we do not report inter-rater agreement; the rule engine
> was checked against 39 references coded independently by hand (agreement 39/39).

### 写法 B（你抽 100 条复核后 —— 推荐）

> … a single annotator assisted by an LLM …, with a second coder independently
> re-coding 100 references (Cohen's κ = **X.XX**). Disagreements were adjudicated
> by discussion. …

**要做的事**：从 `data/sample_paper.csv` 抽 100 条（按 part 分层），人工编码，存成
`annotation/verdicts_paper_h2.csv`（列：`sample_id,h2_verdict`），跑
`python 11_apply_verdicts.py --tier paper` 后 `12_report.py` 会读出 κ。
约 2–3 小时。

### 写法 C（不推荐）

不要写 "we manually verified" 而不提规则与单一标注者——480 条全部人工双编码不现实，
审稿人一算就看得出来。

---

## 5. 论文里需要同步改的其它位置

| 位置 | 现在 | 改成 |
|---|---|---|
| Abstract "10.0% of checked task references point to code that does not exist" | 10.0% | "10.3% do not resolve; hand-validation shows 4.9% are genuinely absent" |
| RQ3 首句 "70.7% fully realized …" | 未变 | 保留，另起一句给 PPV |
| Threats "10.0% is a lower bound" | 方向错 | "10.3% is an upper bound on genuine absence" |
| Table II / RQ3 指标行 | 无 | 加一行 "ghost label PPV = 47.4%" |
| Discussion "one in ten checked tasks is a ghost" | 措辞过强 | "one in ten cited paths do not resolve; half of those are citation artefacts or intentional deletions" |

---

## 6. 数字来源

| 数字 | 出处 |
|---|---|
| 47.4% (42.0–52.7) | `results/paper_rq3_paper.json` → `ppv_true_ghost`, `ci95.ppv_true_ghost` |
| 43.2% / 59.6% | `ppv_true_ghost_archived` / `ppv_true_ghost_proposed` |
| 25.1 / 17.1 / 6.9 / 3.6% | `ghost_code_dist` 的 G5 / G8 / G2 / G9 |
| 4.9% (4.3–5.4) | `corrected_true_ghost.rate_checkable`, `ci95.corrected_rate_checkable` |
| 0/68 | `fn`, `n_exists_evaluable` |
| 16.0% | `n_unverifiable / n_total` |
| ICC 0.75 | `08_power.py` 输出（基于 372 条路径判定） |
