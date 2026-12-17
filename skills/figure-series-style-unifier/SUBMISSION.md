# 系列图素材与风格统一 · v4.0.0

技能名称：`figure-series-style-unifier`（科研绘图 G01）

## 核心定位

解决多张关联科研图稿在对象画法、指定素材、配色、字体、线宽与术语上的不一致问题，并支持在锁定可复用配置的前提下增补或替换系列图稿，同时保证科学内容、节点数、布局方向、数值与单位零篡改。

## v4.0.0 关键升级

1. **三轨闭环与自动缺图发现**：`init` 自动识别 `output_contract.required_files` 中缺失的必需新图并生成 `/app/work/image_model_requests.json` 与预填模板；`build` 支持 `generated_image` / `generated_svg` 一键回填与 `/app/output` 自动发现。
2. **扁平与嵌套契约路径自适应**：自动按 `output_contract.required_files` 将统一后的 SVG 与 PNG 预览输出到精确路径（如 `figures/series_a.svg` 或根目录 `series_a.svg`），并自动对齐常见 `result.json` 字段别名及 `contract_fields` / `result_extra`。
3. **联图色卡可视化与完备可复用配置**：在 `series_contact_sheet.png` 上直接渲染锁定色板条与各面板实测前景 swatches，同步交付 `style_config.json`、`unified-style-config.json`、`assets-mapping.json`、`series-style-guide.md`、`panel-audit.csv` 与 `label-changes.csv`。
4. **消除误阻断陷阱**：将可选人工 `review.sha256` 缺省、未用绑定键、未用保护列表键及可选渲染器缺失降级为 `warnings[]` 提醒，确保真实完整交付稳定输出 `status: "completed"`，同时严格拦住缺图、原图拷贝冒充与科学数值/单位/拓扑漂移。

## 验证与复现

离线示例与单元测试无需联网及外部生图接口：
- 示例构建：`python3 -B examples/run_demo.py ../demo-05`
- 单元测试：`python3 -B -m unittest discover -s tests -v`

详见 [SKILL.md](SKILL.md)、[README.md](README.md) 与 [REVIEWER_GUIDE.md](REVIEWER_GUIDE.md)。
