# MSR 2027 Mining Challenge — LaTeX 论文模板

依据官方 CFP 制作：<https://conf.researchr.org/track/msr-2027/msr-2027-mining-challenge>
（IEEEtran 10pt conference，短论文，双盲评审）

---

## 1. 文件结构

| 文件 | 说明 |
|---|---|
| `main.tex` | 论文正文。已按 CFP 要求排好章节骨架，未写的地方都用红色 `\todo{...}` 标出 |
| `references.bib` | 参考文献。**两个官方数据集的 BibTeX 已经填好**（直接 cite 即可） |
| `README.md` | 本文件：规则速查 + 写作/投稿清单 |
| `main.pdf` | 编译产物，可直接看效果 |

`main.tex` 里所有 `%%` 开头的注释都是中文写作提示，**不会出现在 PDF 里**，定稿时可以整段删掉。

---

## 2. 编译

```powershell
latexmk -pdf main.tex          # 推荐，自动跑 pdflatex + bibtex + 两遍
latexmk -C main.tex            # 清理中间文件
```

手动方式：

```powershell
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

检查页数：

```powershell
pdfinfo main.pdf | Select-String Pages
```

> 当前模板的占位文字只排到 3 页。写满真实内容后应当落在 **4 页正文 + 第 5 页参考文献**。

---

## 3. 官方硬性要求对照表

CFP 原文对这些是"很可能直接 desk reject"的，逐条对照：

| # | 要求 | 本模板中的落点 |
|---|---|---|
| 1 | 必须用 `\documentclass[10pt,conference]{IEEEtran}`，**不得**加 `compsoc` / `compsocconf` | `main.tex` 第 1 行，已固定 |
| 2 | 标题 24pt、正文 10pt；**不得**改动行距、字号、页边距 | IEEEtran 自动处理；模板**故意没有**加载 `geometry`、`microtype`、`setspace` |
| 3 | **正文最多 4 页 + 参考文献 1 页**，不能买页 | 见下节页数预算 |
| 4 | 双盲：不出现作者姓名/单位/可识别链接；自引必须用第三人称 | `\ifanonymous` 开关 + 匿名作者块；见第 5 节清单 |
| 5 | **必须有 Ethics 章节，且放在 Conclusion 之前** | `\section{Ethics Considerations}`（第 VIII 节），已排在结论前 |
| 6 | 必须写明所用数据集的**快照/版本**（如 "July 2026, Zenodo DOI ..."） | 第 III 节 + 摘要，用 `\datasetdate` / `\datasetdoi` 宏统一维护 |
| 7 | 内容需覆盖：问题与动机、数据集版本、方法与工具、结果与启示、结论、贡献 | 章节骨架 I–X 已按此顺序排列 |
| 8 | 录用后作为 **Short Paper** 进入 IEEE Xplore | — |

另外两条来自 CFP 的评审/Oscar 相关要求：

- **Open Science**：只有代码和数据放在**可长期保存的存档**（Zenodo / Figshare）并公开的录用论文，才会被考虑 **Best Mining Challenge Paper Award**。模板里已留 `Data and Code Availability` 一节。
- 评审阶段可以用 <https://anonymous.4open.science/> 做匿名仓库。

---

## 4. 4 + 1 页预算建议

4 页很短，**先定预算再写**，否则一定超页：

| 章节 | 建议篇幅 | 作用 |
|---|---|---|
| Abstract | ~140 词 | 背景 → 缺口 → 数据与做法 → 主要发现 |
| I. Introduction | 0.6 页 | 含 RQ 列表 + 贡献 bullet（评审最先看这里） |
| II. Related Work | 0.3 页 | 太挤就并进 Introduction |
| III. Dataset | 0.6 页 | **数据集版本 + DOI + 你加的过滤条件**（硬性要求 6） |
| IV. Methodology | 0.9 页 | 含 Fig.1 流水线 + Table II 的 RQ↔指标↔数据源映射 |
| V. Results | 1.3 页 | 核心。每个 RQ 一个小节：问题 → 数字 → 解释 |
| VI. Discussion | 0.3 页 | 不要再重复数字，只说"所以呢" |
| VII. Threats to Validity | 0.25 页 | 构造 / 内部 / 外部 |
| VIII. Ethics | 0.2 页 | **硬性要求，不能删** |
| IX. Data & Code | 0.15 页 | 冲最佳论文奖用 |
| X. Conclusion | 0.15 页 | 两个短段，不放新引用、新数字 |
| References | 第 5 页 | 建议 25–35 条 |

**超页急救顺序**（从影响最小到最大）：
1. Related Work 并进 Introduction；
2. Threats 压缩成一段；
3. 大图改小图、去掉一个次要表格；
4. 把 Discussion 的"启示"合并进 Results 结尾。

不要做的：改 `\vspace` 负数、改 `\baselineskip`、换字号、加 `geometry`。这些正是 CFP 警告的 "alterations of spacing, font size" —— 会被直接拒。

---

## 5. 匿名化检查清单（投稿前逐条打勾）

- [ ] `main.tex` 里 `\anonymoustrue`（默认就是），PDF 首页只有 "Anonymous Author(s)"
- [ ] 全文搜索 `\thanks`：没有未匿名的基金号
- [ ] 搜索 `github.com/`、`zenodo.org/record`、`huggingface.co/`：**没有带你自己用户名的链接**
- [ ] 自引都是第三人称："X et al. showed~\cite{...}"，不是 "our previous work~\cite{...}"
- [ ] 致谢（Acknowledgment）整节删掉
- [ ] PDF 属性里的 Author 字段为空（可用 Adobe Reader「文件→属性」确认）
- [ ] 匿名仓库链接（`anonymous.4open.science`）能正常打开

录用后出 camera-ready 时，把 `\anonymoustrue` 改成 `\anonymousfalse`，真实的 `\IEEEauthorblockN{...}` 块就自动启用了。

---

## 6. 两个可选数据集（选一个或两个都用）

CFP 给了两个社区数据集，选题时可任选其一或组合：

**GitSkills**（agent skills）
- 3,797,117 个 `SKILL.md` 文件出现 → 1,877,981 个不同内容
- 282,200 个仓库，195,841 个账号，2026 年 7 月采集
- 附带 7,264,865 个捆绑文件、458,548 条抽样提交历史
- Zenodo DOI `10.5281/zenodo.21875637`；HF 镜像 `mvaccargiu/gitskills`
- 预印本 arXiv:2608.10906
- 文献里已有的事实：**50.5% 的采集文件是逐字复制**（做"重用/克隆"类 RQ 时可以直接引用）

**SpecMine**（spec-driven development 产物）
- 470,795 个 `spec.md`/`specs.md`，覆盖 73,030 仓库，17 个 SDD 工具
- 另有 Kiro 普查：98,574 个 requirements/design/tasks 产物，12,910 仓库
- 18 个工具族；每个 spec 39 个解析特征；780,335 条提交；2,421,323 条 spec→code 追溯引用
- 精选层：581 个仓库的 5,992 个涉及 spec 的 PR
- Zenodo DOI `10.5281/zenodo.22102779`；HF 镜像 `ShyAgarwal/specmine`
- 预印本 arXiv:2608.25202

`references.bib` 里两个数据集的 **inproceedings 正式引用**和 **arXiv 预印本**都已按 CFP 原文填好：

```latex
\cite{gitskills2027}          % 正式会议引用
\cite{gitskills2026preprint}  % 预印本
\cite{specmine2027}
\cite{specmine2026preprint}
```

---

## 7. 重要日期与提交（AoE 时区）

| 事件 | 日期 |
|---|---|
| 摘要截止 | **2026-12-18** |
| 论文截止 | **2026-12-23** |
| 录用通知 | 2027-01-19 |
| Camera-ready | 2027-01-26 |

- 提交系统（HotCRP）：<https://msr2027-challenge.hotcrp.com/>
- CFP 明确鼓励**先提交标题/摘要/作者信息**，等 PDF 写完再传，这样冲突域可以早建立。
- 会议：MSR 2027，2027 年 4 月 26–27 日，爱尔兰都柏林（与 ICSE 2027 同地）。

---

## 8. 常见 desk reject 原因（自查）

1. **超页**（4 页是硬上限，参考文献只能多占第 5 页）
2. 用了 `compsoc` 选项，或改过页边距/行距/字号
3. 没有 Ethics 章节，或把它放在了 Conclusion 之后
4. 没写数据集快照/版本号（"the GitSkills dataset" 这种含糊说法不够）
5. 泄露作者身份（含 GitHub 链接、致谢、第一人称自引）
6. 同时投别处（concurrent submission 属严重学术不端）

---

## 9. 模板里几个好用的宏

| 宏 | 用途 |
|---|---|
| `\todo{...}` | 红色 TODO 标记，定稿前全文搜索 `TODO` 清零 |
| `\dataset` | 数据集名，写成 `\dataset{}` 避免吞空格 |
| `\datasetdate` | 数据集快照时间，当前 `July 2026` |
| `\datasetdoi` | 数据集 DOI，当前 GitSkills 的 Zenodo DOI |
| `\anonymoustrue` / `\anonymousfalse` | 双盲 / camera-ready 切换 |

换数据集时只改这三个宏即可，全文自动同步 —— 这也是满足硬性要求 6 最省事的办法。
