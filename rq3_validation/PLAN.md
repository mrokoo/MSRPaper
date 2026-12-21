# RQ3 幽灵完成 —— 人工验证抽样实施方案

> **⚠ 本文件是设计稿，保留原貌以便追溯。落地后有两处被实测推翻，以 [FINDINGS.md](FINDINGS.md) 为准：**
> 1. §8.2 的"350 条 → ±4.3pp"忽略了聚类效应。实测仓库内 ICC(1)=0.752、deff≈2.89，真实精度要差 2.9 倍。改为「每仓只抽 1 条」（`--tier spread`）。
> 2. §1 修正 2 曾把"42.6% 裸文件名"当作假阳性来源。发布方的解析器本来就对裸名做整树兜底，这个判断作废。

> 目标：把 "10.0% 的已勾选任务引用了不存在的代码" 从一个**自动标签**升级成一个**被测过精度的测量**。
> 现状：RQ3 是全稿唯一没有任何人工验证的结论，也是审稿人最可能写进 weakness 的地方。
> 日期：2026-12-06；论文截止 2026-12-23，可用 17 天。

---

## 0. 这个验证要产出什么

**论文里能写的一段（约 5 句）**：

> To validate the ghost label, we hand-checked N of the 34,227 flagged references, sampled within five strata of repository-level resolution rate. P% are genuinely missing at the anchor commit, Q% are path-resolution failures (the artifact exists under another path), and R% are not code paths at all. Re-weighting, the ghost rate is X% (95% CI a–b) rather than the automated 10.0%. Two coders agreed on Z% of a 100-reference subsample (Cohen's κ = k).

这一句话同时解决三件事：① 论文正文 10.0% 的可信度；② Threats 里"lower bound"那句的方向错误；③ 8.28% / 10.31% / 12.6% 三个数之间的口径混乱。

**不产出**：不需要新图；一张 6–8 行的小表可选。

---

## 1. 对你四步方案的三处修正

你的流程（小规模跑通 → 抽样 → 拉仓库 → AI 查 → 人工复核）方向完全对。三处必须改：

### 修正 1：两侧抽样，不只抽 ghost

只从 ghost 桶抽样，只能得到 **PPV（precision）**——"被标 ghost 的里面有几分真"。但论文要报的是**校正后的发生率**，它同时取决于漏检率（FN）：`exists=1` 的引用里有可能是"路径存在但内容是空壳/无关文件"，那也是 ghost。

所以：**ghost 桶抽 ~320 条估 PPV，exists 桶抽 ~100 条估 FN。** 同样的标注成本，换来一个双边估计，以及一个有 CI 的校正率。这是从"我们抽查了一下"升级到"我们做了测量研究"的关键一步。

### 修正 2：加一个诊断性分层变量——仓库级解析率

这是我在你数据里发现的最有价值的东西。定义：

```
仓库解析率 = #{已勾选且 exists=1} / #{已勾选且 exists∈{0,1}}
```

即"这个仓库里，勾选过的引用有多大比例能被成功定位"。真实分布：

| 仓库解析率 | 仓库数 | 覆盖 ghost 引用 | 占全部 ghost |
|---|---|---|---|
| **0%**（整仓从未解析成功） | **272** | **3,180** | **9.3%** |
| (0, 25%] | 77 | 2,173 | 6.3% |
| (25, 50%] | 240 | 1,962 | 5.7% |
| (50, 75%] | 507 | 5,404 | 15.8% |
| (75, 100%) | 2,650 | 21,508 | 62.8% |

解析率 = 0 的仓库里，**没有任何一条**勾选引用被成功定位。这不像是"作者全都造假"，更像是**路径约定问题**（引用相对 change 目录而非仓库根、monorepo 子目录、spec 与代码分仓）。

**一个已经暴露出来的具体案例**：论文现在写的 "the worst repository is 1,880/1,880"，仓库是 `liverty-music/specification`，它的**解析率正好是 0.0%**。仓库名就叫 specification——很可能是一个**只放规格、代码在别处**的仓。如果是这样，这 1,880 条不是"作者造假"，而是"规格仓与代码仓分离"这一完全不同的现象。**审稿人一旦点开这个仓库，这句话就会从证据变成把柄。**

把它做成第一层分层变量，直接回答"ghost 是造假还是路径没对上"。

### 修正 3：AI 不当 gold standard，盲法 + 机器可校验的留证

AI 的定位是**把人工从"大海捞针"降级成"核实证据"**，不是给出判定。三条硬约束：

1. **AI 看不到它被抽中的原因**（不能告诉它"这条被标为 ghost"），否则必然确认偏误。
2. **AI 必须给出 evidence_path + evidence_quote**，且这两项由**确定性代码**校验：路径必须在候选列表里、引文必须在该 commit 的文件里真实存在。校验不过 → 强制降级为 `not_found`。这一步在机制上杀掉幻觉。
3. **人工是最终判据**。AI 与人工的一致性只作为工具指标报告，不作为结论依据。

---

## 2. 为什么值得做：真实的抽样框结构

### 2.1 ghost 总量与聚集

| 指标 | 值 |
|---|---|
| 已勾选引用（`task_done=1`） | 340,914 |
| 已勾选且可校验 | 332,049 |
| **ghost（勾选 ∧ 不存在的锚点路径）** | **34,227** |
| ghost 涉及仓库 | 3,746 |
| 每仓 ghost 数：中位 / p90 / max | 3 / 20 / 1,880 |
| top-1 仓库占 ghost | 5.5% |
| top-20 仓库占 ghost | 17.0% |
| ghost 数 ≥100 的仓库 | 25 个，覆盖 18.5% |

### 2.2 引用的"结构可疑度"（这是最需要验证的假设）

| 类别 | 占 ghost |
|---|---|
| **裸文件名**（无目录，如 `image.test.ts`、`ConfirmWaitlistEntryCommand.cs`） | **42.6%**（14,569） |
| 技术名 / 纯扩展名（如 `next.js`、`.ts`） | 9.2%（3,134） |
| 有完整目录 | 57.4% |

裸文件名是个大问题：`domain/Entities/X.cs` 能在仓库根定位，但 `X.cs` 只能按"仓库根下的 X.cs"解释。若作者本意是"任意位置下叫 X.cs 的文件"，则解析必然失败——**这是系统性的假阳性来源**。

**试点的 19 条 ghost 抽样里，58%（11/19）是裸文件名或通配/模板占位**：

```
ReportFilters.vue                      裸文件名
McpAcceptanceTestBase.cs               裸文件名
ConfirmWaitlistEntryCommand.cs         裸文件名
favorite-button.tsx                    裸文件名
image.test.ts                          裸文件名（且重复出现 2 次）
tests/{id}/results/Create.vue          模板占位（{id} 不是真实路径）
src/adapters/word/ApplySuggestionCommand*.test.ts   通配
```

> 注意：19 条是试点，**不能下结论**。但它足以说明"10% 很可能被高估"，并把编目表的重点定为：裸文件名、通配、模板占位、跨仓。

### 2.3 抽样成本约束（决定必须用整群抽样）

对 ghost 桶做简单随机抽样，需要克隆的仓库数是：

| 抽 n 条 ghost | 期望涉及仓库数 |
|---|---|
| 100 | 89 |
| 200 | 168 |
| 300 | **242** |
| 400 | 307 |

242 个仓库的克隆不可接受。改成**两阶段整群抽样（先抽仓库，再在仓库内抽引用）**后：

| 方案 | 仓库数 | 引用数 |
|---|---|---|
| 整群 main | **70（ghost）+ 20（exists）= 90** | ~350 |

**克隆量降到 1/3，且样本量反而够。** 代价是设计效应（deff），需要在分析时用按仓库聚类的 bootstrap。

---

## 3. 抽样设计

### 3.1 定义

- **抽样框**：`openspec_code_refs` 中 `task_done=1` 且 `exists_at_anchor∈{0,1}` 的 332,049 条
- **单元**：一条 task→code 引用（引用级，与论文 10.0% 的口径一致）
- **两桶**：
  - ghost 桶（`exists_at_anchor=0`，34,227 条）
  - exists 桶（`exists_at_anchor=1`，297,822 条）
- **分层**（仅 ghost 桶）：仓库级解析率 5 档（见 §1 修正 2）
- **两阶段**：层内等概率抽仓库 → 仓库内等概率抽 min(k, n_i) 条引用

### 3.2 分配（已实现并跑通）

| 层 | 仓库数 | 抽仓库 m_h | 仓库内 k | 预期引用 |
|---|---|---|---|---|
| 0% | 272 | 10 | 6 | 60 |
| (0,25%] | 77 | 8 | 6 | 48 |
| (25,50%] | 240 | 10 | 6 | 60 |
| (50,75%] | 507 | 14 | 6 | 84 |
| (75,100%) | 2,650 | 28 | 6 | 168 |
| **ghost 合计** | 3,746 | **70** | | **~420（实际受 n_i<6 影响，约 350）** |
| exists 整群 | 6,086 | 20 | 5 | 100 |

### 3.3 权重

```
层 h 内仓库 i：w_repo = N_h / m_h
仓库 i 内引用 j：w_ref  = n_i / k_i
总权重          w_ij  = w_repo × w_ref
```

### 3.4 已实现

脚本：[`analysis/31_rq3_validation_sample.py`](analysis/31_rq3_validation_sample.py)

```powershell
$py = "D:\SW\Python\Python314\python.exe"
& $py analysis\31_rq3_validation_sample.py --tier pilot   # 10 仓库 / 39 引用，跑通流程
& $py analysis\31_rq3_validation_sample.py --tier main    # 90 仓库 / ~450 引用，正式用
```

输出到 `out/validation/`：

- `sample_<tier>.csv`：一行一条引用，含 `sample_id / part / stratum / repo_name / anchor_sha / code_path / is_bare / is_tech / depth / resolution_rate / weight / task_text` 以及留给人工填的 `ai_* / h1_* / h2_* / adjudicated` 空列
- `sample_<tier>_summary.json`：分层与样本量汇总

**`task_text` 已经自动抽出来了**（试点 39/39 命中），内容就是 tasks.md 里带复选框的那一行：

```
- [x] 4.1 新建 `backend/api/fact_check.py`，实现 `POST /api/generate/fact-check`（校验 workflow_status == draft_completed，触发 FactCheckPipeline）
```

标注者不需要再翻仓库找上下文，这一步省掉大量时间。

> `pilot` 的权重不可用于推断（m=1 的层权重波动极大，试点 `weight_sum` 346,696 vs 总体 332,049）。推断只用 `main`。

---

## 4. 仓库准备与锚点解析

### 4.1 克隆

```bash
# 只要历史 + 树，不要全部 blob；按需取文件
git clone --filter=blob:none --no-checkout https://github.com/<owner>/<repo>.git repos/<owner>__<repo>
cd repos/<owner>__<repo>
git rev-parse --verify <anchor_sha>^{commit}   # 锚点是否存在
git ls-tree -r --name-only <anchor_sha> > tree.txt
```

- **一次只保留 5–10 个仓库**，处理完即删，避免磁盘爆掉
- 单仓设超时（建议 180s）；失败记为 `unverifiable`，**不要**当成 ghost
- 并行度 4–6（GitHub 匿名克隆有速率限制）
- `anchor_sha` 在数据集里 34,227 条**全部非空**（已验证），但仍可能因 force-push 不可达，需逐条 `rev-parse` 记录

### 4.2 锚点不可达时的处理

| 情况 | 处理 | 计入 |
|---|---|---|
| 锚点 commit 存在 | 正常判定 | ghost / not ghost |
| 锚点不存在（force push） | 记录 `anchor_unreachable` | `unverifiable`，**不计入 ghost 分子也不计入分母** |
| 仓库已删除 / 转私有 | 记录 `repo_unavailable` | `unverifiable` |
| 仓库存在但锚点为孤儿分支 | 试 `git fetch origin <sha>` | 同上 |

> 必须**单独报告不可验证的比例**，并对它做上下界敏感性：全算 ghost / 全不算 ghost 各给一个校正率，取区间。

---

## 5. AI 辅助检查协议

### 5.1 分工：确定性代码做检索，LLM 只做判读

| 步骤 | 由谁做 | 内容 |
|---|---|---|
| ① 路径判定 | **代码** | `git cat-file -e <sha>:<code_path>` |
| ② 候选生成 | **代码** | 裸名匹配、同名不同目录、rename 检测、关键词检索 |
| ③ 语义判读 | **LLM** | 给定候选文件内容 + 任务原文，判断是否有工件实现了该任务 |
| ④ 证据校验 | **代码** | evidence_path 是否在候选里、evidence_quote 是否真出现在该文件中 |
| ⑤ 最终判定 | **人** | 打开证据文件确认 |

**绝不让 LLM 去做 ① ② ⑤。** ①②本身确定性可算，交给 LLM 只会引入噪声；⑤必须是人。

### 5.2 候选生成规则（步骤 ②）

按优先级，每条最多保留 20 个候选：

```python
basename = posixpath.basename(code_path)
stem     = posixpath.splitext(basename)[0]

# R1 精确同路径（已由 ① 排除）
# R2 同名文件出现在任意目录
git ls-tree -r --name-only <sha> | grep -F "/{basename}"
# R3 同名不同扩展（X.ts / X.tsx / X.js）
git ls-tree -r --name-only <sha> | grep -E "(^|/){re.escape(stem)}\.[a-z]+$"
# R4 rename 历史（路径被改过）
git log --follow --diff-filter=R --name-status <sha> -- <code_path>
# R5 任务文本关键词：从 task_text 里抽反引号内的路径/接口名/类名，逐个 grep
```

### 5.3 LLM 输入（盲法）

```
[任务原文]        task_text（原样，含 - [x]）
[被引用路径]      code_path
[锚点]            anchor_sha（只作为标签，不解释）
[仓库语言/规模]    如 TypeScript, 412 files
[候选文件清单]    路径 + 前 60 行（上限 8 个文件 / 24KB）

问题：在 commit <sha> 上，是否存在实现了上述任务所要求内容的代码工件？
      只能从下列判定中选择，并给出证据。
```

**禁止出现在 prompt 里的词**："ghost"、"missing"、"flagged"、"does not exist"、以及任何暗示该条已被判为异常的信息。

### 5.4 输出 schema（强制 JSON）

```json
{
  "verdict": "exists_elsewhere | not_found | not_a_path | implemented_later | unverifiable",
  "evidence_path": "src/foo/Bar.cs 或 null",
  "evidence_quote": "该文件中能证明实现了任务的 1-3 行原文 或 null",
  "note": "≤2 句，仅描述判断依据"
}
```

- `temperature=0`，记录 **模型名 + 版本 + prompt 的 sha256 + 完整 transcript**（放进 `out/validation/ai_runs/`），复现包要能回放
- 一次调用只处理一条引用，不批量（批量会诱导模式化判断）

### 5.5 证据校验（步骤 ④，机器执行，不可省）

```python
assert verdict != "not_found" → evidence_path in candidates
assert evidence_quote 是该文件在 <sha> 上的子串（去掉空白与标点后比对）
否则：verdict 强制降级为 "not_found"，并打标 evidence_rejected
```

试点阶段把 `evidence_rejected` 的比例当作**AI 幻觉率的直接估计**，写进方法学说明。

---

## 6. 编目表（codebook）

这是整个验证的核心。判定必须**互斥且穷尽**。

### 6.1 ghost 桶（被标为 ghost 的引用）

| 码 | 名称 | 判定条件 | 算不算真 ghost |
|---|---|---|---|
| **G1** | 真实缺失 | 锚点上找不到任何实现该任务的工件（含同名/同功能） | ✅ 算 |
| **G2** | 位置漂移 | 工件存在，但路径与引用不同（改名/移动/换了目录） | ❌ 解析失败 |
| **G3** | 裸名可解析 | 引用是裸文件名，目标文件存在于子目录 | ❌ 解析失败 |
| **G4** | 跨仓实现 | 代码在本仓不存在，但出现在同 owner 的另一仓库 / monorepo 子仓 | ❌ 仓库拓扑，需单列 |
| **G5** | 非路径 | 通配符、模板占位 `{id}`、库名、扩展名、URL | ❌ 解析噪声 |
| **G6** | 事后实现 | 锚点不存在，但 `git log` 显示该文件在锚点之后被创建 | ⚠️ 单独一类：勾选超前于代码 |
| **G7** | 不可验证 | 仓库/锚点不可达、子模块、LFS 缺失 | ⚪ 排除 |

**报告时**：G1 = 真 ghost；G2+G3+G4 = 解析失败；G5 = 噪声；G6 单独报告（这个类别对论文叙事很有价值——说明"勾选先于代码"而不是"凭空造假"）。

### 6.2 exists 桶（估漏检）

| 码 | 名称 | 判定条件 | 算不算漏检 |
|---|---|---|---|
| **E1** | 真实现 | 文件存在且内容确实对应任务 | ❌ |
| **E2** | 空壳 | 文件存在但只有 TODO/占位/空实现 | ✅ 漏检 |
| **E3** | 同名无关 | 文件存在但内容与任务无关（如恰好有同名 `index.ts`） | ✅ 漏检 |
| **E4** | 不可验证 | 同 G7 | ⚪ |

### 6.3 裁决顺序（防止编码者自由发挥）

```
1. 仓库/锚点不可达?           → G7 / E4，停
2. 路径是通配/模板/库名?       → G5，停
3. 路径存在于锚点?
   ├─ 是 → 看内容：对应任务? → E1 : E2/E3
   └─ 否 → 4
4. 同名文件存在于其他目录?     → G3（裸名）或 G2（有目录）
5. 同名不同扩展 / rename 历史? → G2
6. 同 owner 其他仓库有?        → G4
7. git log 显示锚点后才创建?   → G6
8. 都不是                      → G1
```

---

## 7. 人工二次检查

### 7.1 盲法安排

| 角色 | 看到什么 | 看不到什么 |
|---|---|---|
| H1（第一编码者） | 任务原文、路径、仓库、AI 证据 | 该条是否被标 ghost |
| H2（第二编码者） | 同上，**不含 AI 输出** | H1 的判定、AI 判定 |
| 裁决者 | 全部 | — |

### 7.2 双编码与 κ

- 随机抽 **100 条**（ghost 桶 80 + exists 桶 20），H1、H2 独立编码
- 计算 **Cohen's κ**（先二分类：真 ghost / 非 ghost；再算 7 类细分的 weighted κ）
- **κ < 0.6 → 先修 codebook，再重编**，不要硬上
- 报告 κ 与原始一致率；分歧由裁决者定，并记录分歧原因分布（这本身是可写进论文的材料）

### 7.3 剩余样本

- H1 从 AI 的 `evidence_path` 打开文件核实；**AI 说 not_found 的，H1 必须自己做一次规则 4–7 的检索**
- 若 H1 推翻 AI 判定，记录 `h1_vs_ai = disagree` 及原因

---

## 8. 统计与报告

### 8.1 估计量

设 ghost 桶第 h 层抽 m_h 个仓库、仓库 i 内抽 k_i 条，判定真 ghost 为 `y_ij ∈ {0,1}`：

```
PPV̂ = Σ_h Σ_i Σ_j w_ij · y_ij  /  Σ_h Σ_i Σ_j w_ij
```

exists 桶同理得 `FN̂`。

**校正后发生率**（以"已勾选且可校验" 332,049 为分母）：

```
ĝ = ( 34,227 · PPV̂  +  297,822 · FN̂ ) / 332,049
```

若论文改用"全部已勾选" 340,914 作分母，把分母换掉即可（两个都报最稳）。

### 8.2 区间

用**按仓库聚类的 bootstrap**（复用 `out/results/robustness.json` 里已有做法），重抽仓库而非引用，1000 次。这会把设计效应自动吸收进去，不需要手算 deff。

预估精度（按 deff≈1.4）：

| ghost 样本量 | PPV 的 95% CI 半宽（p̂=0.7） |
|---|---|
| 100 | ±8.1pp |
| 200 | ±5.7pp |
| **350** | **±4.3pp** |
| 400 | ±4.0pp |

exists 桶若 n=100 且 0 例漏检，用 rule of three：**FN < 3%**（95% 上界）。这已经足够支撑"漏检不是主要问题"的结论。

### 8.3 论文里必须回避的三个坑

1. **不要只报 PPV 就宣称"真实率是 X%"**——必须同时报 FN，或明确说"忽略漏检项"（并给出 0–3% 的界）。
2. **不要用试点数据下结论**（19 条）。
3. **不要把不可验证项悄悄丢掉**——给出"全算 / 全不算"的上下界。

---

## 9. 试点验收标准（Tier 1）

跑完 `--tier pilot` 后逐条打勾，全过才进 main：

- [ ] 39 条 manifest 字段齐全，`task_text` 命中率 ≥ 95%（当前 39/39 ✅）
- [ ] 10 个仓库中 ≥ 8 个克隆成功，锚点可达率 ≥ 90%
- [ ] AI 输出 JSON 合法率 100%，`evidence_rejected` 比例有记录
- [ ] 两位编码者在 20 条上一致率 ≥ 80%（否则改 codebook）
- [ ] 单条平均处理时间 ≤ 6 分钟（含克隆摊销）
- [ ] 至少发现 1 个 G4 跨仓案例或 G6 事后实现案例（验证编目表覆盖得住真实情况）

---

## 10. 排期与成本

| 天 | 工作 | 产出 |
|---|---|---|
| D1 | 克隆脚本 + 锚点解析 + 候选生成（确定性部分） | `resolve.csv`：每条引用的 exists / candidates |
| D2 | AI 预检跑 pilot 19 条；H1+H2 独立编码 20 条 | 修订后的 codebook v2 |
| D3 | 跑 `--tier main` 抽样（90 仓库 / ~450 引用）；批量克隆+解析 | 完整 manifest |
| D4–D6 | 人工 320 条（H1）+ 100 条双编码（H2） | 判定表 |
| D7 | 聚类 bootstrap + 写进论文 + 改 Threats | 段落 + 表 |

单条人工耗时估计 2–3 分钟（`task_text` 已给出，主要是打开证据文件核实）。320 条 ≈ 12–16 小时，两天可完成。

---

## 11. 效度威胁（写进论文）

1. **仓库消失**：数据集 2026-07 采集，验证在 2026-12 执行，中间可能有仓库删除/转私有。必须报告比例，并对不可验证项做上下界。
2. **锚点不可达**：force-push 会让 `anchor_sha` 失效。同上。
3. **monorepo 子目录约定**：若 tasks.md 的路径是相对 change 目录而非仓库根，则整类引用会被系统性误判为 ghost。这由 G2/G3 捕获，并在结论中说明。
4. **spec-only 仓库**：如 `liverty-music/specification`（1,880 条 ghost、解析率 0%）——代码不存在于本仓不是作者的错。
5. **LLM 的乐观/悲观偏差**：用 100 条人机对照量化，不用"我们用了 GPT-x"搪塞。
6. **抽样框限制**：只覆盖 OpenSpec 语料的 task→code 引用，这是 RQ3 的定义域，需在正文说明。

---

## 12. 附：RQ3 的另一半（accretion）要不要也验

RQ3 还报 "80.5% 增生、56.6% 原子"。这部分**机械性更强**（归档日期解析 + canonical 文件末次编辑时间），假阳性风险低于 ghost，但仍有：

- 归档目录名里的 `<date>` 解析错误
- canonical 文件"末次编辑"落在归档日 ±3 天内纯属巧合
- 同名 capability 在多处出现

**建议**：时间不够时**只验 ghost 这一半**，并在正文把 accretion 明确降级为"机制性代理指标（proxy）"，同时在 Threats 里承认未做人工验证。这比两个都做一半更诚实，也更容易过审。

若要做，最小方案：按 acc 分层抽 60 条，人工核对 `lag` 的天数计算是否正确，报告差错率即可（半天工作量）。

---

## 13. 需要你决定的三件事

1. **样本量**：默认 350+100。若时间紧，退到 200+60（PPV CI ±5.7pp），仍可支撑结论。
2. **AI 用什么模型**：建议用你能稳定访问的最强模型 + 固定版本，并把 transcript 存档。论文里只需说"an LLM-based assistant, transcripts archived"，不必点名。
3. **是否公开验证数据集**：如果把 350 条标注（含仓库名）放进复现包，会成为很强的 open-science 加分项。注意论文正文里只能用 `R1..R90` 编号，避免与"最差仓库"点名冲突。

---

*已创建文件：`analysis/31_rq3_validation_sample.py`（抽样器，已跑通 pilot）、`out/validation/sample_pilot.csv`（39 条）、`out/validation/sample_pilot_summary.json`。未修改任何既有脚本或结果。*
