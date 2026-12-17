# G01 系列图素材复用与风格统一 — 领域规则与生图风格锁模板（v4.0）

## 1. SVG 统一与安全护栏细则（Path A & Path B）

1. **色值与样式归一**：`harmonize()` 自动将 `#rgb`、`#rrggbb`、`rgb()`、`rgba(..., 1)`、`hsl()` 与 CSS 颜色名归一为 6 位小写十六进制后匹配 `color_remapping`，同时覆盖属性、行内 `style` 与 `<style>` 块并保留 `!important`、透明/无填充、虚线与零宽线条。
2. **素材绑定隔离**：`bind()` 替换明确声明的 `rect`/`image`/`circle`/`ellipse` 槽位或 `allow_group_replace: true` 的无文本 `<g>` 槽位（自动计算几何包围盒或使用 `slot_box`）；支持矢量 SVG 与无损原字节 PNG/JPEG 等比嵌入，自动为内部 ID 与 CSS 选择器添加无冲突前缀并记录源素材 SHA-256。
3. **科学符号与数值不变量**：`panel_check()` 强制校验每条 `<text>` 节点中的数值、科学记数法、比较符（`<=`/`>=`/`≤`/`≥`/`±`）、反应箭头（`→`/`⇌`）、上下标基线、单位大小写（区分 `mg` 与 `Mg`、`mW` 与 `MW`）及 `protected_by_file` 整词保留；术语替换自动区分数量后的单位（如 `12 J`）与独立变量（如 `J =`）。
4. **渲染后端优先级**：含 `<marker>`、`<linearGradient>`、`<radialGradient>`、`<pattern>`、`<mask>` 或 `<style>` 的 SVG 优先调用 `resvg-py`，其次 `rsvg-convert`、`CairoSVG`，最后回退 `PyMuPDF`（使用 `PyMuPDF` 时提醒目视核对箭头与渐变）。
5. **线性面板编排（`panel_plan`）**：支持横排或竖排 1–8 个有序节点与相邻有向边，自动按锁定 `style_tokens` 生成可编辑 SVG 与 PNG 预览，并在 `/app/work/panel-readback.json` 记录前景墨量与节点核查。

## 2. 生图模型系列风格锁定提示词模板（Path C）

当输入为位图或 `missing_required_figures` 需要调用宿主生图/图像编辑工具时，每次处理一张目标图，同时传入视觉锚点图 `reference_raster` 与案例指定的全部素材图，使用如下结构化提示词：

```text
Generate/update Figure <K> (<output_filename>) in a unified scientific figure series matching
the attached Style Reference (<reference_raster>) and reusing the exact supplied object assets (<asset_list>).

Locked Series Style Rules (MUST stay 100% consistent across all figures):
- Visual style: <flat clean scientific vector / consistent line weight / clean background>
- Color palette: Primary=<#...>, Secondary=<#...>, Accent=<#...>, Background=<#FFFFFF>
- Typography: <font_family>, consistent label hierarchy, crisp legible glyphs, no overlap or clipping
- Shared object assets: reuse identical shape, color, and proportions for <object_A>, <object_B>

Exact Scientific Content to Preserve (DO NOT alter counts, order, directions, numbers, or units):
- Layout orientation & node count: <e.g., left-to-right, exactly 4 stages>
- Arrows & flow directions: <Stage 1 -> Stage 2 -> Stage 3 -> Stage 4>
- Exact labels, symbols & units: <list exact verbatim strings>
```

### 回填与非阻断复核规则
- 将真实成图放入 `/app/output/<契约路径>`（或写入 `image_requests[i].generated_image` / `generated_svg` 指向 `/app/work/...` 由 `build` 自动复制并登记）。
- 引擎会严格拦截**缺图**、**直接拷贝输入原图**或**拿自动 SVG 预览冒充新图**；对已真实交付且独立生成的新图，若未填写可选 `review.sha256` / `review.observations`，仅记温和警告 `visual_review_recommended` 供目检确认，不会错误将 `result.json["status"]` 降级为 `partial`。

## 3. 位图可选像素自检配置（`raster_checks`）

对含清晰独立水平/竖直实心直箭头的位图，可在 `series-spec.json` 追加：

```json
{
  "raster_checks": {
    "panel_b.png": {
      "size": [1536, 1024],
      "regions": [{"name": "module_a", "box": [120, 200, 480, 460], "min_ink": 0.01}],
      "arrows": [{"box": [490, 310, 610, 360], "direction": "right", "threshold": 100}]
    }
  }
}
```

## 4. `output_contract` 路径与字段对齐

- `required_files` 同时支持路径字符串（如 `"figures/series_a.svg"`）和对象（`{"path": "figures/series_a.svg", "required": true}`）。
- `build` 自动识别扁平或子目录输出路径并自动生成 `style_config.json`、`unified-style-config.json`、`assets-mapping.json`、`series-style-guide.md`、`panel-audit.csv`、`label-changes.csv` 与带色卡的 `series_contact_sheet.png`。
- 常见顶层契约字段（`figures`、`unified_figures`、`svg_files`、`png_files`、`style_config_path`、`asset_mapping`、`consistency_audit`、`summary`、`evidence` 等）自动填充，任意自定义字段可通过 `contract_fields`、`result_extra` 或 `result_overrides` 写入。
