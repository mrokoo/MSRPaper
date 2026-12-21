# RQ3 幽灵完成人工验证 —— 归档

独立的验证工作区。**只读 `../data/` 的发布数据，不修改 `../out/`、`../paper/` 或任何既有结果。**

上游设计见 [`PLAN.md`](PLAN.md)，实施过程中测出来的结论见 [`FINDINGS.md`](FINDINGS.md)，编码标准见 [`codebook.md`](codebook.md)。

---

## 状态

| 环节 | 状态 | 产物 |
|---|---|---|
| S1 抽样（两侧 + 5 层 + 两阶段整群） | ✅ 完成 | `data/sample_pilot.csv`(39) / `data/sample_main.csv`(415) |
| S2 克隆 + 锚点解析 + 候选生成 | ✅ 完成 | `data/resolve_pilot.csv` / `data/resolve_main.csv` |
| S3 AI 预检提示包 | 🟡 pilot 30 份完成；main 已生成 93 份，其余按仓库按需补齐 | `transcripts/<tier>/*.prompt.md` |
| S3 判定合并 + 证据机器校验 | ✅ 完成（pilot） | `data/sample_pilot.csv` 的 `ai_*` 列 |
| S4 评分（PPV / FN / 校正率 / bootstrap） | ✅ 可跑（pilot 用 AI 判定） | `results/validation_pilot.json` |
| **S5 人工标注（327 ghost + 88 exists）** | ⬜ **待做** | `data/sample_main.csv` 的 `h1_*` / `h2_*` 列 |
| S5 双编码 100 条 + κ | ⬜ 待做 | — |
| S6 汇总 | ✅ 可跑 | `results/findings_numbers.json` |
| S7 标签一致性核对 | ✅ 完成 | `results/label_agreement.json`（372/372 = 100%） |
| S8 样本量 / 设计效应 | ✅ 完成 | `08_power.py` 输出 |
| **S9 论文正式抽样** | ✅ 完成 | `data/sample_paper.csv`（**400 ghost + 80 exists / 474 仓库**） |
| S10 规则判读 | ✅ 完成 | `annotation/verdicts_paper_rule.csv`（373 条）+ `transcripts/paper/DIGEST.md`（107 条） |
| S10b 逐条判读 | ✅ 完成 | `annotation/verdicts_paper_manual.csv`（107 条，覆盖 100%） |
| S11 合并判定 | ✅ 完成 | `data/sample_paper.csv` 的 `final_code`（480/480） |
| **S12 论文出表** | ✅ 完成 | `results/paper_rq3_paper.{json,md}` + `paper_paragraph.md` |
| 人工双编码 κ | ⬜ **仍需人工**（2–3 小时，见 `results/paper_paragraph.md` §4 写法 B） |

### 结果一句话

路径缺失率 10.3%（发布值）→ 其中只有 **47.4%** 是真实缺失 → **校正后 4.9%（95% CI 4.3–5.4）**。
另外 52.6% 分别是：非代码路径 25.1%、删除/重命名任务 17.1%、实现在别处 6.9%、通配展开 3.6%。
详见 [`FINDINGS.md`](FINDINGS.md) §4。

### 为什么是 400 + 80

- 仓库内 **ICC(1) = 0.752**，所以**每仓只抽 1 条**（m=1 → deff=1）。
- 400 条 ghost → 总体 PPV 的 95% CI 半宽 **±4.5pp**；按 (archived × 解析率 5 档) 2×5 分层后，
  归档子集（n≈302）**±5.2pp**、未归档子集（n≈107）**±8.7pp**。
- 80 条 exists → 漏检率在 0 例时 95% 上界 **3.8%**（rule of three）。
- 代价是 474 次克隆（约 75 分钟机器时间），人工/模型标注量与 290 条方案相当。

---

## 目录

```
rq3_validation/
├── PLAN.md                    上游实施方案（设计稿）
├── FINDINGS.md                实施发现 + 对论文的影响
├── codebook.md                编码手册 v1.1（G1–G8 / E1–E4）
├── README.md                  本文件
├── scripts/
│   ├── common.py              共享定义（路径、分层、引用分类）
│   ├── 01_sample.py           S1 抽样
│   ├── 02_resolve.py          S2 克隆 + 锚点解析 + 候选
│   ├── 03_ai_precheck.py      S3 提示包 / 判定合并 / 证据校验
│   ├── 04_score.py            S4 PPV / FN / 校正率 / bootstrap / κ
│   ├── 05_task_kind_probe.py  删除类任务占比（全量）
│   ├── 06_resolve_summary.py  汇总成 findings_numbers.json
│   ├── 07_label_agreement.py  与发布标签 resolved_path 的一致性核对（规则 100% 复现）
│   ├── 08_power.py            样本量 / ICC / 设计效应 / CI 宽度
│   ├── 09_sample_paper.py     论文正式抽样（2×5 分层，每仓 1 条）
│   ├── 10_judge_rules.py      确定性规则判读 + 生成 DIGEST
│   ├── 11_apply_verdicts.py   合并 rule/manual 判定
│   ├── 12_report.py           论文出表（PPV / 校正率 / 判定码分布）
│   ├── probe_sampling_frame.py / probe_anchor_strata.py   抽样框结构探针
│   └── _*.py                  一次性调试脚本（digest / spotcheck / pilot 判定写入）
├── data/                      抽样表、解析结果、任务类型
├── repos/                     克隆仓库缓存（可删，重跑会重建）
├── transcripts/<tier>/        盲法提示包 + 上下文 JSON
├── annotation/                判定回填表（ai_verdicts_*.csv）
├── results/                   评分与汇总 JSON
└── logs/                      长任务日志
```

---

## 怎么跑

环境：`D:\SW\Python\Python314\python.exe`（pyarrow 26.0.0 / pandas 3.1.0）。脚本内自适应 `__file__` 定位，必须**在 `scripts/` 目录下执行**，或把该目录加入 `PYTHONPATH`。

```powershell
$py = "D:\SW\Python\Python314\python.exe"
cd rq3_validation\scripts

# S1 抽样（确定性，seed=20261206）
& $py 01_sample.py --tier pilot      # 10 仓库 / 39 引用
& $py 01_sample.py --tier main       # 118 仓库 / 415 引用

# S2 解析（会联网克隆，pilot 约 3 分钟，main 约 25 分钟）
& $py 02_resolve.py --tier pilot --workers 4
& $py 02_resolve.py --tier main  --workers 6

# S2b 全量任务类型（读 420MB parquet，约 3 分钟）
& $py 05_task_kind_probe.py

# S3 提示包
& $py 03_ai_precheck.py --mode bundle --tier pilot
& $py 03_ai_precheck.py --mode bundle --tier main --repo alibaba/druid   # 按仓按需（推荐）
& $py 03_ai_precheck.py --mode bundle --tier main --limit 20             # 只生成前 20 份
& $py 03_ai_precheck.py --mode dump   --tier pilot --id S0021            # 看单条
# 判完后把结果写进 annotation/ai_verdicts_<tier>.csv，再合并：
& $py 03_ai_precheck.py --mode merge  --tier pilot

# S4 评分
& $py 04_score.py --tier pilot --source ai
& $py 04_score.py --tier main  --source h1     # 人工标注完成后

# S6 汇总
& $py 06_resolve_summary.py

# S7 与发布标签的一致性核对（不需要人工，随时可跑）
& $py 07_label_agreement.py

# S8 样本量 / 设计效应
& $py 08_power.py
```

冒烟测试用 `--limit N` 只跑前 N 个仓库。

---

## 判定的两个入口

### 人工（正式用）

在 `data/sample_main.csv` 里填 `h1_verdict`（G1–G8 / E1–E4），然后：

```powershell
& $py 04_score.py --tier main --source h1
```

编码标准见 [`codebook.md`](codebook.md)。判定时只能看 `task_text` / `code_path` / `anchor_sha` 与仓库内容，**不要看 `ai_verdict`**——那是另一路独立判断，看了就破坏盲法。

### AI 预检（辅助，不能作为结论）

`annotation/ai_verdicts_<tier>.csv` 四列：

```csv
sample_id,ai_verdict,ai_evidence_path,ai_evidence_quote,ai_note
S0001,implemented_here,backend/api/fact_check.py,"from fastapi import APIRouter, Depends, HTTPException",fact-check 路由已实现
```

`ai_verdict` 取值：`implemented_here | implemented_elsewhere | stub_only | unrelated_existing | not_found | not_a_path | implemented_later | deletion_task | unverifiable`

**证据会被机器校验**：`evidence_path` 必须在候选集合里（或等于原路径），`evidence_quote` 必须逐字出现在该 commit 的该文件里（空白归一后比对）。校验不过 → 强制降级为 `not_found` 并标记 `evidence_rejected`。`findings_numbers.json` 里的 `evidence_rejected` 就是幻觉率的直接估计。

---

## 数据字典（`data/sample_<tier>.csv`）

| 列 | 含义 |
|---|---|
| `sample_id` | 引用编号 S0001…，论文里只用这个，不出现仓库名 |
| `part` | `ghost`（估 PPV）/ `exists`（估漏检） |
| `stratum` | ghost 桶的 5 档仓库解析率分层 |
| `code_path` | 任务引用的路径 |
| `task_text` | tasks.md 里那一行的原文（含 `- [x]`） |
| `depth` / `is_bare` / `is_tech` / `is_glob` | 路径结构特征 |
| `archived` | 是否已归档（关键后分层变量） |
| `resolution_rate` | 仓库级：勾选引用被成功定位的比例 |
| `weight` | 设计权重 = (N_h/m_h) × (n_i/k_i) |
| `ai_*` | AI 预检判定与证据 |
| `h1_*` / `h2_*` / `adjudicated` | 人工判定与裁决 |

`data/resolve_<tier>.csv`：`status`（`missing` / `path_exists` / `clone_failed` / `anchor_missing`）、`candidates`（JSON）、`added_after`、`first_add`、`tree_n`。

---

## 设计上几个不能动的点

1. **盲法**：提示包里不出现 ghost/missing/flagged 等词；人工不看 AI 判定；AI 不看发布标签。
2. **证据机器校验**：模型说"存在"必须给路径 + 逐字引文，否则降级。这是唯一能挡住幻觉的机制。
3. **不可验证从分母剔除**：`G7`/`E4`/空 不进 PPV 分母（当成 0 会系统性压低 PPV），其影响用上下界单独报告。
4. **先分层后加权**：仓库级解析率是诊断性分层变量，`archived` 是后分层变量；直接算总体平均会掩盖 9.0% vs 17.7% 的差异。
5. **试点只用来暴露问题，不用来出数**：pilot 每层 1 个仓库，权重被放大到 272–44,732，任何加权结论都不可用。

---

## 已知限制

- **聚类效应吃掉了大半样本量**：路径判定的仓库内 ICC(1)=0.752，deff≈2.89。
  `main`（284 条 / 86 仓库）的有效样本量只有 **98**，PPV 的 CI 半宽约 **±17.8pp**。
  要用 PPV 出精确数字，请用 `--tier spread`（每仓 1 条，290 条 / 290 仓库，±10.4pp）。
  **在 ICC=0.75 的数据上，加引用不加仓库是浪费标注预算。**
- 克隆与 `git show` 依赖网络；`--filter=blob:none` 的部分克隆在取 blob 时会逐次联网，提示包生成较慢（main 全量约 40–100 分钟）。`repos/` 缓存可保留以免重拉。
- 仓库流失不可逆：41 条引用的仓库已删除，只能记为不可验证。
- 删除类任务的识别是正则（`delete/remove/rename/move/drop/extract` + 中文），偏保守：混写句（"Create X after deleting Y"）会被计为删除类，需要人工编码时复核。
- `exists` 桶的漏检率在试点是全 0，rule-of-three 上界 20%，样本不足；主样本 88 条可把上界压到 ~3.4%。

---

## 版本

- seed = 20261206（抽样可完全复现）
- codebook v1.1（v1.0 → v1.1：新增 G8 删除类任务）
- 数据快照：SpecMine July 2026；`T_snap = 2026-07-01`
- 验证执行日：2026-12-06
