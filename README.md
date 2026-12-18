# 北化分站第二期 · 科研 Skills v4.2.0

本轮更新覆盖九项任务。下表中的任务名链接到使用说明，末列链接到各题的测试方法。题号沿用原清单，07 未纳入本轮。

| 题号 | 任务 | v4.2.0 的主要变化 | 单元测试 / 专项检查 |
| --- | --- | --- | ---: |
| 01 | [科研数据清洗](skills/scientific-data-cleaner/SKILL.md) | 区间两端分别换算单位，± 后的不确定度仅按比例缩放。两类记录独立计数，保留真实零值。 | [8 / 6](skills/scientific-data-cleaner/benchmarks/BENCHMARK.md) |
| 02 | [统计分析与解读](skills/statistical-analysis-interpreter/SKILL.md) | 在配对 t 检验旁报告 Wilcoxon 符号秩敏感性分析，区分零差值、并列秩和非零配对数。 | [64 / 6](skills/statistical-analysis-interpreter/benchmarks/BENCHMARK.md) |
| 03 | [科研数据可视化](skills/research-data-visualizer/SKILL.md) | 各图型按列识别缺失码。折线图分列观测数与绘制点数，相关热图报告变量对的有效样本数。 | [23 / 6](skills/research-data-visualizer/benchmarks/BENCHMARK.md) |
| 04 | [多步骤数据分析](skills/multistep-scientific-data-analysis/SKILL.md) | 允许指定主表，自动分析排除编号列。联表前显示匹配行数、缺失键与重复键，用户确认后才执行。 | [70 / 7](skills/multistep-scientific-data-analysis/benchmarks/BENCHMARK.md) |
| 05 | [系列图素材与风格](skills/figure-series-style-unifier/SKILL.md) | 解析嵌套素材清单和中文别名。按清单目录解析路径，遇到同名歧义时保留原图并提示核对。 | [23 / 6](skills/figure-series-style-unifier/benchmarks/BENCHMARK.md) |
| 06 | [图中文字与双语排版](skills/figure-text-bilingual-fixer/SKILL.md) | 中文在上或英文在上的选择贯穿提示词、排字、裁切检查与交付核验，保留共享符号和已批准译文。 | [34 / 10](skills/figure-text-bilingual-fixer/benchmarks/BENCHMARK.md) |
| 08 | [论文转学术 PPT](skills/paper-to-slides-architect/SKILL.md) | CSV 和 TSV 表格支持按行分段续页，重新打开演示稿逐格核对文字、单位和数值，报告缺失行。 | [37 / 8](skills/paper-to-slides-architect/benchmarks/BENCHMARK.md) |
| 09 | [学术 PPT 编辑](skills/academic-slide-editor/SKILL.md) | 按段号和出现次数定位重复短语，逐步核对同一文本框或单元格上的多次修改。 | [35 / 6](skills/academic-slide-editor/benchmarks/BENCHMARK.md) |
| 10 | [PPT 模板适配](skills/slide-template-adapter/SKILL.md) | 重排幻灯片后重建内部跳转，保存后核对链接目标、按钮动作和文本内容。 | [36 / 6](skills/slide-template-adapter/benchmarks/BENCHMARK.md) |

## 本地验证

九题共通过 **330 项单元测试**和 **61 项专项检查**。统计分析另通过 492 项 SciPy 与 NumPy 数值对照。以上结果来自本地测试，未进行新一轮平台评测。

进入任一题的目录后，按该题 README 安装依赖，再运行以下命令。

```bash
python -B -m unittest discover -s tests -v
python -B benchmarks/run_ablation.py
```

## 使用与复现

- 每题的 `SKILL.md` 说明输入、运行方式和验收步骤。`SUBMISSION.md` 说明适用范围，`LICENSE.txt` 为 MIT 许可证。
- 04 的联表候选只作建议。确认主表粒度、键含义和匹配情况后，再把选定的步骤加入清洗计划。
- 06 的双语行序检查不能替代对实际图稿的逐标签复核。08–10 的回读检查也需配合渲染预览判断排版效果。
- 各题的 `GITHUB_URL.txt` 指向对应版本的源码目录。复现实验时请使用相同提交中的脚本、样例与测试。
