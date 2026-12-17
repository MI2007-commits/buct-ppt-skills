# 系列图素材与风格统一复核指南（v4.0.0）

先按 [README.md](README.md) 运行离线示例与单元测试。以下相对路径以示例输出目录为基准。

1. 检查 `output/sequence.svg`、`output/sequence.png`、`output/style_config.json`、`output/series-style-guide.md` 与 `output/series_contact_sheet.png`（含锁定色板条与面板前景 swatches）。
2. 运行 `python3 -B output/verify_series_style.py output` 核对 `series-manifest.json` 与 `assets-mapping.json` 文件摘要。
3. 若使用宿主图像生成工具，核对 `work/image_model_requests.json` 与实际交付位图；文件与解码像素不得与输入原图或自动 SVG 预览雷同。

## 异常核查项

- 确认复用同一素材的两个槽位分别正确隔离 ID/样式且几何比例未畸变。
- 任意修改已验收 PNG 的像素后，`verify_series_style.py` 应检出哈希变化并返回非零退出码。
