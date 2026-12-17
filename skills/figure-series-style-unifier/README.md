# 系列图素材与风格统一 (`figure-series-style-unifier`)

版本 4.0.0 · MIT

统一科研系列图的视觉风格、配色板、字体、线宽、规范术语与可复用素材映射，同时零篡改保留原有科学内容、节点数量、布局方向、数值与单位。

## 核心能力

- **三轨执行**：支持原生可编辑 SVG 统一（Path A，含 CSS/ID 隔离图标槽位与无损 PNG/JPEG 嵌入）、线性新面板编排（Path B，`panel_plan`）与宿主生图模型风格锁回填（Path C，`image_model_requests.json` + `generated_image`/`generated_svg`）。
- **契约与路径自适应**：自动解析 `output_contract.required_files`（同时兼容字符串与 `{"path": ...}` 对象、扁平根目录与嵌套 `figures/` 目录），自动输出 `style_config.json`、`unified-style-config.json`、`assets-mapping.json`、`series-style-guide.md`、`panel-audit.csv`、`label-changes.csv` 与 `result.json`。
- **联图色卡复核**：自动生成带顶部锁定色板与每图前景 swatches 的 `series_contact_sheet.png`，辅助快速目检全系列色彩与版式一致性。
- **非自伤式审计**：区分真正阻塞项（缺图、非法 SVG、数值/单位/拓扑漂移、未改动原图冒充新图）与温和建议项（未填人工 `review.sha256`、额外未绑定槽位、可选渲染器缺失），避免合理交付被误判为 `partial`。

## 离线示例与测试

在技能根目录运行（Windows 下可用 `python` 替换 `python3`）：

```bash
python3 -B examples/run_demo.py ../demo-05
python3 -B -m unittest discover -s tests -v
```

运行环境要求：Python 3.9+、Pillow；SVG 转 PNG 预览优先使用 `resvg-py`、`rsvg-convert`、`CairoSVG` 或 `PyMuPDF`；位图新图生成由宿主图像工具提供。

完整执行流程见 [SKILL.md](SKILL.md)，领域规则与提示词模板见 [references/domain-rules.md](references/domain-rules.md)，验收核查见 [REVIEWER_GUIDE.md](REVIEWER_GUIDE.md)。
