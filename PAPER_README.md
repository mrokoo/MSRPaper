# MSR 2027 Mining Challenge — 论文稿

## 论文

**Born Frozen: A Large-Scale Study of the Lifecycle, Origins, and Binding of
Spec-Driven Development Artifacts**

- 数据集：SpecMine，July 2026，Zenodo DOI `10.5281/zenodo.22102779`
- 篇幅：正文 4 页 + 参考文献 1 页（共 5 页，符合 CFP 硬限制）
- 结构：3 个 RQ（生命周期 / 生成方式 / 兑现与增生）、3 张表、1 张双栏图、22 条参考文献
- 双盲：`\anonymoustrue`，PDF 元数据 Author 为空

## 文件

| 文件 | 说明 |
|---|---|
| `main.tex` | 论文正文（已替换模板内容；原模板备份为 `main_template.tex`） |
| `main.pdf` | 编译产物（5 页） |
| `references.bib` | 参考文献（原模板备份为 `references_template.bib`） |
| `fig_lifecycle.pdf` / `.png` | 图 1：KM 生存曲线 + 分窗风险率 |
| `main_template.tex` | 官方模板原稿（未改动） |

图 1 由 `E:\Program\复现\analysis\30_paper_figure.py` 从原始 parquet 重新计算生成；
其余数字来自复现管线的 `out/results/*.json`（见 `E:\Program\复现\README_复现说明.md`）。

## 编译

```powershell
latexmk -pdf main.tex          # 推荐
latexmk -C main.tex            # 清理
```

## 投稿前待办

1. **匿名仓库链接**：`Data and Code Availability` 目前写的是
   “anonymized supplementary material”。投稿时请换成真实的
   `anonymous.4open.science` 链接（或 HotCRP 附件），录用后换成 Zenodo DOI。
2. **作者信息**：录用后把 `\anonymoustrue` 改为 `\anonymousfalse`，填写真实
   `\IEEEauthorblockN/A`；删除 `\textit{Double-anonymous review copy}`。
3. **参考文献**：当前 22 条，建议补到 25–30 条；可补 SDD 工具文档、
   requirements 质量、文档演化等。
4. **AI 使用声明**：`Ethics` 中已按实际情况披露 LLM 辅助写代码/改文字；
   如投稿政策要求更细（模型名/版本），请补充。
5. 用官方 IEEE PDF eXpress 检查一遍字体嵌入与页数。

## 论文与复现报告的关系

论文只呈现“研究发现”，不复述复现过程。复现报告中的测量修正被压缩成
Discussion 里的三条 measurement cautions：
(i) `N30/n` 与 frozen30 的定义循环；
(ii) V4 有序量表非单调；
(iii) V5 深度 ≈ 篇幅（控制字节后偏相关 0.013）。
