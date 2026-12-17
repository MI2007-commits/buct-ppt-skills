# 科研绘图文字修正与中英双语排版 · v4.0.0

技能名称：`figure-text-bilingual-fixer`（科研绘图 G04）

## 核心定位

锚定双账号实测稳定的 v2.0.0 双轨架构（轨道 A 生图模型 + 零漂移羽化回贴，轨道 B 确定性 Pillow 精排），面向科研图稿文字纠错、短标签扩长与中文/英文/双语排版提供全流程质量保障与契约洁净交付。

## v4.0.0 精准升级

1. **科学记号不可拆分折行与排版增强**：新增科学计数法与复合单位（`1.20×10⁻³ mW`、`5.0 × 10⁻³ mol L⁻¹`、`18.3 ± 0.5 mW`）、统计阈值与置信区间（`p < 0.001`、`95% CI`、`n = 6`）原子不断行保护，支持 `rotate_degrees` 竖排轴标签、CJK+上下标字形自动回退与框边中位底色自动采样。
2. **3× 放大前后对比审核板与定量保真指标**：`audit_sheet.png` 升级为 **3× 放大前后对比条** 并附顶部 `Outside Changed / MAE / SSIM` 汇总条；`composite` / `guard-composite` 自动输出含 `outside_changed_pixels`、`mae` 与 `ssim` 的 `composite_report.json`（非零漂移作温和告警，不设误伤硬阻断）。
3. **契约对齐与 `/app/output` 语言锁洁净**：自动交付 `output_contract` 要求的精确输出图片名、`labels_check.json`、`label_verification.json`、`label_verification.md` 与 `result.json`（兼容 `contract_fields` / `result_extra` / `result_overrides`），自动清理或告警草稿与错误语言副本。

## 离线验证

- 单元测试：`python3 -B -m unittest discover -s tests -v`
- 对抗消融：`python3 -B benchmarks/run_ablation.py`

详见 [SKILL.md](SKILL.md)、[README.md](README.md) 与 [REVIEWER_GUIDE.md](REVIEWER_GUIDE.md)。
