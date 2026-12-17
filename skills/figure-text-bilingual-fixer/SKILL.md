---
name: figure-text-bilingual-fixer
description: Correct scientific labels, numbers, chemical/math symbols, units, and Chinese/English/bilingual typography on raster figures (G04). Combines AI image-model editing with zero-drift feathered back-compositing (guard-composite) and surgical Pillow typesetting (non-splittable scientific units/exponents/p-values/CI, CJK+symbol fallback, median-tone background sampling), plus coordinate grid/font discovery, 3x zoomed before/after audit sheets, language-lock /app/output hygiene, and contract-safe label verification delivery.
license: MIT
metadata:
  version: "4.0.0"
  compatibility: "Python 3.9+ with Pillow (optional fontTools / tesseract)"
---

# 科研绘图｜G04 文字修正与中英双语排版（v4.0）

> 预算护栏：**64 请求 / 900 秒 / 16,384 tokens**。按 **盘点定位 (`init`) → 双轨改图与零漂移回贴 (`composite` / `typeset`) → 3× 放大目检与洁净交付 (`build` + `verify`)** 三步闭环执行，详尽字段字典与生图提示词模板见 [references/domain-rules.md](references/domain-rules.md)。

## 不可违背的 4 条红线

1. **逐字逐符号零差错**：严格按 `/input/task.md`、`capability_scope.json`、`terms.json` 与 `font_rules.json` 执行；保留大小写（`mW`≠`MW`、`mg`≠`Mg`）、正负号、上下标（`CO₂`、`10⁻³`、`L⁻¹`）、希腊字母、统计标注（`p < 0.001`、`95% CI`）与括号限定语，绝不擅自缩写、删减或自译未授权术语。
2. **语言版本硬锁定**：`requested_language_mode` 仅取 `zh` / `en` / `bilingual`；严格只交付案例要求的语言版本，**绝不因中文提问擅改要求保持英文的图稿**，也**不在 `/app/output/` 夹带多余或错误语言版本副本**。
3. **非目标图形零破坏**：除授权文字区外，原有曲线、数据点、误差条、分子结构、箭头、坐标刻度、图例配色与非目标文字原样保留。
4. **契约精确对齐**：最终产物文件名与顶层字段严格遵守 `/input/case.json` 的 `output_contract`；不虚报未执行的生图调用或目视核查。

---

## 第 1 步：盘点输入、网格定位与字体发现（`init`）

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" init \
  --case /input/case.json --input /input --work /app/work --output /app/output
cp /app/work/labels-spec.starter.json /app/work/labels-spec.json
```

> 仅首次复制 starter 模板，后续直接在 `/app/work/labels-spec.json` 上修改，切勿覆盖。

阅读 `/app/work/corpus-digest.md`（汇集 `environment/resources.yaml`、契约目标文件名 `contract_targets`、可用中英与科学符号字体、`font_rules.json`、`terms.json` 与可选 OCR 候选框），打开 `/app/work/grid_overlay.png` 直读像素框 `[左, 上, 右, 下]` 并标记 `protected_boxes`（邻近箭头/曲线/图例）。

---

## 第 2 步：双轨改图与零漂移保护（按复杂度二选一）

### 轨道 A（优先：复杂科研图、纹理背景、上下标公式、整图流程图翻译）
1. 查 `corpus-digest.md` 中的 `environment/resources.yaml`，将原图传入平台生图/编辑模型，按 [references/domain-rules.md](references/domain-rules.md) 模板给出逐条精确替换清单、目标语言与禁改区域，保存模型原稿至 `/app/work/model_edited.png`。
2. 运行自动尺寸对齐 + **框内羽化零漂移回贴**（数学保证框外像素 100% 与原图一致，自动在 `/app/work/composite_report.json` 记录 `outside_changed_pixels`、`mae` 与 `ssim`，并输出含 **3× 放大前后对比条** 的 `/app/work/audit_sheet.png`）：

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" composite \
  --source /input/original.png --edited /app/work/model_edited.png \
  --spec /app/work/labels-spec.json --output /app/output/figure.png \
  --work /app/work --feather 3 --tone-match
```

- 也支持等价别名子命令 `guard-composite`；未手填逐项 `box` 时加 `--auto-boxes` 自动聚类变化区；在规格中写 `"edit_mode": "model_composite"` 与 `"composite_report": "composite_report.json"`。
- 若整图流程图因译文伸缩导致全画布重排，可将终图存至目标输出路径，设 `"edit_mode": "model_full_canvas"` 并填写关键 `protected_boxes` 核验非目标 MAE。

### 轨道 B（确定性精排：纯色/已去字底图的精准横排、竖排或双语两行）
纯色底图可省略 `--clean`（支持 `"background": "#ffffff"` 或 `"background": "auto"` 自动采样框边中位底色）；纹理底图将去字层存至 `/app/work/clean.png` 并可配 `erase_box` + `dark_ink_threshold`。在规格中设 `"edit_mode": "typeset"`、`"typeset_report": "layout.json"`：

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/typeset.py" \
  /input/original.png /app/work/labels-spec.json /app/output/figure.png /app/work/layout.json \
  --rules /input/font_rules.json --clean /app/work/clean.png
```

自动按 `font_rules.json` 约束取最大字号，保护科学计数法/复合单位/统计标注不断行（如 `1.20×10⁻³ mW`、`5.0 × 10⁻³ mol L⁻¹`、`p < 0.001`、`95% CI`），支持 `rotate_degrees`（`90`/`-90`/`270`）、CJK+上下标字形回退及每行 `contrast_p10 >= 3.0`。

---

## 第 3 步：3× 放大目视复核与洁净交付（`build` + `verify`）

打开 `/app/work/audit_sheet.png`（查看 **3× 放大前后对比条** 与顶部 `Outside Changed / MAE / SSIM` 指标）及最终成图逐字核对：拼写、小数点与正负号、上下标、单位大小写、双语两行顺序（共用缩写填 `shared_label_reason`，纠错双语填 `approved_secondary`）、删除项（`action: "delete"`, `expected_text: ""`）及非目标图形零残影。全部确认后再将 `verified_in_figure`、`font_rules_followed`、`non_target_graphics_preserved` 置为 `true`（词表中原图未出现项列入 `not_in_figure_terms`）：

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" build \
  --spec /app/work/labels-spec.json --case /input/case.json \
  --input /input --work /app/work --output /app/output
python3 -B /app/output/verify_labels_fix.py /app/output
```

### `output_contract`、语言锁与 `/app/output` 洁净终检清单
- [ ] **精确产物名对齐**：自动对齐 `output_contract` 指定的目标图片名（默认 `figure.png`），同步生成 `labels_check.json`、`label_verification.json`、`label_verification.md` 与 `result.json`（支持 `contract_fields` / `result_extra` / `result_overrides`）。
- [ ] **语言锁与目录洁净**：仅保留案例要求的语言版本成图，自动清理或告警 `/app/output/` 中的临时草稿图（`model_edited*.png`/`draft_*.png`）及多余错误语言副本。
- [ ] **4 维质量收口**：① 文字/数字/符号/单位 100% 准确；② 语言版本严格匹配；③ 排版清晰无重叠无断词；④ 非目标图形与逻辑关系零漂移。若发现缺陷，针对性返修后重跑至 `BUILD PASS`。
