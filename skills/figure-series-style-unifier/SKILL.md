---
name: figure-series-style-unifier
description: Unify visual style, reusable icons/assets, terminology, color palette, typography, and stroke hierarchy across a series of related scientific figures (G01) while preserving scientific content, node counts, layout direction, values, and units. Supports editable SVG harmonization, linear panel composition, and style-locked host image-model generation with automatic backfill, flat/nested output_contract alignment, swatch-annotated contact sheets, and reusable config delivery.
license: MIT
metadata:
  version: "4.0.0"
  compatibility: "Python 3.9+ with Pillow (optional resvg-py / rsvg-convert / cairosvg / pymupdf for SVG previews; host image tool for raster generation)"
---

# 科研绘图｜G01 系列图素材复用与风格统一（v4.0）

> 预算护栏：**64 请求 / 900 秒 / 16,384 tokens**。按 **盘点画像 (`init`) → 三轨路由执行（Path A 矢量统一 / Path B 新面板编排 / Path C 生图模型回填）→ 联图复核与契约交付 (`build` + `verify`)** 完成闭环。详尽规则与提示词模板见 [references/domain-rules.md](references/domain-rules.md)。

## 不可违背的 4 条核心红线

1. **科学内容与拓扑零篡改**：完整保留每张图的对象与节点数量、阶段顺序、布局方向、箭头起止点、数值、有效数字、单位大小写（`mW`≠`MW`、`mg`≠`Mg`）、比较符、上下标与图例定量语义；严禁臆造数据或借用参考图数值。
2. **指定素材与风格真复用**：同一对象跨图复用同一指定素材（SVG/PNG/JPEG 图标）与同一套锁定的视觉规范（`style_tokens`、`color_remapping`、`term_replacements`、`assets_map`）；增补或替换图稿严格沿用同一套配置与视觉锚点。
3. **如实交付且契约对齐**：严格遵守 `/input/case.json` 的 `case_id`、`output_contract` 顶层字段和精确文件路径（支持扁平 `series_a.svg` 与嵌套 `figures/series_a.svg` 自动路由）；真实交付成图、可复用配置与 `result.json`，绝不拿输入原图或自动 SVG 预览冒充生图模型新图。
4. **工作区与输入隔离**：只读 `/input`，中间稿与规格写入 `/app/work`，最终产物写入 `/app/output`；禁止把脚本复制到 `/app/output`。

---

## 第 1 步：盘点素材、风格偏差与契约缺口（`init`）

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/series_style_engine.py" init \
  --case /input/case.json --input /input --work /app/work --output /app/output
cp /app/work/series-spec.starter.json /app/work/series-spec.json
```

> 仅首次复制 starter 模板，后续修订直接在 `/app/work/series-spec.json` 上编辑，切勿覆盖。

阅读 `/app/work/corpus-digest.md`、`material-index.json` 与 `/input/task.md`，锁定 5 项事实：
- `case_id`、目标语言与 `output_contract` 要求的全部字段与文件路径（扁平或子目录）；
- 自动识别的 `style.json`（兼容嵌套 `typography`/`palette`/`geometry`）、`assets_map.json`、`terms.csv` 与 `environment/resources.yaml`；
- 每张主 SVG 的字体、色值、偏差色 `off_palette`、线宽与图标槽位 `slots`，以及每张输入位图的尺寸、宽高比与主色板；
- `missing_required_figures`：契约要求但输入中尚不存在的必需新图（已自动写入 `/app/work/image_model_requests.json` 并在 starter 中预填请求）；
- 确认本案属于 **统一已有系列**、**增补新图** 还是 **替换单图**（只替换单图时，其余图作参照，不重复重绘）。

---

## 第 2 步：按任务形态三轨路由执行

### Path A — 可编辑 SVG 系列图统一（默认优先）
适用于输入为 `.svg` 且需保留原生可编辑矢量结构的图稿。在 `/app/work/series-spec.json` 填写：
- `target_svgs`：列出本轮需统一的主 SVG 相对路径（自动排除 `assets/`/`icons/` 纯图标）；
- `style_tokens`：填 `font_family`、`palette`/主色及必要的 `font_size_map`/`border_radius`/`stroke_width`；
- `color_remapping`：将 `off_palette` 偏差色映射到锁定色板（支持 `#rgb`/`#rrggbb`/`rgb()`/`rgba()`/`hsl()` 与 CSS 色名）；
- `term_replacements`：核对自动导入的 `terms.csv` 规范词表（自动区分单位如 `12 J` 与变量 `J =`）；
- `asset_bindings`：按主图绑定 `target_id`（支持 `rect`/`image`/`circle`/`ellipse` 及 `allow_group_replace: true` `<g>` 槽位，兼容 SVG 与无损 PNG/JPEG 嵌入并自动隔离 ID/CSS）；
- `protected_by_file`：逐图列出须保留的关键数值/单位/术语。

### Path B — 新面板编排或混合矢量交付
- **线性流程新图（1–8 节点）**：仅当工单明确给出全部节点、标签、素材与相邻有向边时，在 `series-spec.json` 设置 `"panel_plan": "<input_json>"`，引擎自动按同一 `style_tokens` 编排可编辑 SVG + PNG 预览并输出 `/app/work/panel-readback.json`。
- **复杂分支/自定义可编辑 SVG**：严格复用同一 `style_tokens`、`assets_map` 与 `viewBox` 生成 SVG 写入 `/app/output/<契约路径>`，并登记到 `delivered_figures`（引擎同样执行跨图字体/色板/术语一致性审计并自动补渲染 PNG 预览）。

### Path C — 宿主生图/图像编辑模型 + 极简回填
当输入为位图（`.png`/`.jpg`）或工单要求调用生图模型新增/重绘面板时：
1. 查看 `corpus-digest.md` 中的 `environment/resources.yaml` 与 `/app/work/image_model_requests.json`，每次处理一张目标图，同时传入同一视觉锚点 `reference_raster` 与案例指定的全部对象素材图，按 [references/domain-rules.md](references/domain-rules.md) 模板锁定色板 hex、字体风格、画法质感、对象数量、阶段顺序与箭头方向；
2. 将生图结果保存到 `/app/work/gen_<name>.png`（或直接保存到 `/app/output/<契约路径>`），在 `series-spec.json` 对应 `image_requests` 条目写入 `"generated_image": "/app/work/gen_<name>.png"`（或 `"generated_svg"`），或直接把输出路径加入 `delivered_figures`；纯位图任务设 `"target_svgs": []`；
3. 如实做目视核对；无需手动计算 SHA-256 阻塞构建（填写可选 `review` 可记录人工复核摘要，未填写仅记温和提醒 `visual_review_recommended`，不会将已交付成图降级为 `partial`）；仅当缺图或提交未改动原图/预览拷贝时才会报错。

---

## 第 3 步：构建、联图色卡复核与契约验收（`build` + `verify`）

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/series_style_engine.py" build \
  --spec /app/work/series-spec.json --case /input/case.json \
  --input /input --work /app/work --output /app/output
python3 -B /app/output/verify_series_style.py /app/output --input-dir /input
```

### `output_contract` 与 4 维终检清单
- [ ] **路径与字段对齐**：检查 `/app/output/result.json`、`validation.json` 与 `/app/work/delivery-gaps.json`；引擎已按 `output_contract.required_files` 自动适配扁平或嵌套输出路径（如 `figures/series_a.svg`），并自动生成 `style_config.json`、`unified-style-config.json`、`assets-mapping.json`、`series-style-guide.md`、`panel-audit.csv`、`label-changes.csv` 与 `series_contact_sheet.png`。若契约声明了自定义顶层字段，写入 `contract_fields` 或 `result_extra` 即可自动注入。
- [ ] **联图色卡目检**：打开 `/app/output/series_contact_sheet.png`（含顶部锁定色板条与各面板实测前景 swatches）并排确认：① 对象、指定素材与数量 100% 准确；② 全系列画法、配色、底色与字体统一；③ 数值、单位大小写、上下标与箭头方向零漂移；④ 边缘文字无裁切重叠。若单图存在偏移，仅定点修复该图后重跑 `build` 与 `verify`。

---

## 最小 `series-spec.json` 参考片段

```json
{
  "case_id": "G01_EXAMPLE",
  "style_tokens": {
    "font_family": "DejaVu Sans",
    "primary_color": "#0072B2",
    "secondary_color": "#D55E00",
    "background": "#FFFFFF"
  },
  "color_remapping": {"#ff0000": "#D55E00", "steelblue": "#0072B2"},
  "term_replacements": {"OldTerm": "CanonicalTerm"},
  "assets_map": {"reader": "assets/plate_reader.svg"},
  "asset_bindings": {
    "series/series_a.svg": [{"target_id": "slot_reader", "asset": "assets/plate_reader.svg", "stage": "read"}]
  },
  "protected_by_file": {"series/series_a.svg": ["5 mW", "37 °C"]},
  "target_svgs": ["series/series_a.svg", "series/series_b.svg"],
  "delivered_figures": [],
  "image_requests": [
    {"file": "figures/series_c.png", "reference": "series/ref.png", "assets": ["assets/plate_reader.svg"],
     "brief": "Add Panel C matching locked palette and layout.", "preserve": ["3 stages", "5 mW"],
     "generated_image": "/app/work/gen_series_c.png"}
  ],
  "contract_fields": {}
}
```
