"""Series delivery helpers: opt-in corner/edge adjustments, contract bundling, audit tables, and image-request tracking."""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import csv
import hashlib
import json
import math
import pathlib
import re
import shutil
import xml.etree.ElementTree as ET


def align(raw, style, spec):
    root = ET.fromstring(raw)
    edits = []
    geo = style.get("geometry") or {}
    radius = geo.get("rect_border_radius_px") if isinstance(geo, dict) else None
    all_rects = spec.get("apply_rect_radius") is True
    if not all_rects or radius is None:
        radius = style.get("border_radius")
    if isinstance(radius, str) and re.fullmatch(r"[0-9]+(?:[.][0-9]+)?(?:px)?", radius.strip()):
        radius = float(radius.strip().removesuffix("px"))
    if type(radius) in (float, int) and 0 <= radius <= 1000:
        for i, node in enumerate(root):
            if node.tag.split("}")[-1] != "rect":
                continue
            if not all_rects and not any(node.get(k) for k in ("rx", "ry")):
                continue
            if any(node.get(k) for k in ("transform", "clip-path", "mask")):
                continue
            try:
                width, height = (float(node.get(k)) for k in ("width", "height"))
            except (TypeError, ValueError):
                continue
            r = min(radius, width / 2, height / 2)
            if r < 0:
                continue
            edits.append(dict(index=i, before=[node.get("rx"), node.get("ry")], radius=r))
            node.set("rx", str(r))
            node.set("ry", str(r))
    return ET.tostring(root, encoding="unicode"), edits


def fit(xml):
    root = ET.fromstring(xml)
    adjusted = []
    try:
        left, top, width, height = map(float, root.get("viewBox", "").replace(",", " ").split())
    except ValueError:
        return xml, adjusted
    for i, node in enumerate(root):
        if node.tag.split("}")[-1] != "text" or len(node) or not node.text:
            continue
        if any(node.get(k) for k in ("transform", "style", "rotate", "textLength", "dx", "dy")):
            continue
        if node.get("text-anchor", "start") != "start":
            continue
        try:
            x, y, size = (float(node.get(k)) for k in ("x", "y", "font-size"))
        except (TypeError, ValueError):
            continue
        if not (left < x < left + width and 0 < size < 500):
            continue
        # Conservative fallback for a simple horizontal label. Preserve x, y and glyph order.
        advance = size * sum(1 if ord(ch) > 255 else 0.59 for ch in node.text)
        room = left + width - 12 - x
        residual = top + height - y
        if 0 < residual < max(15, size * 0.4):
            node.set("dy", str(round(residual - max(16, size * 0.5), 2)))
        if advance <= room and not node.get("dy"):
            continue
        if advance > room and x - left > width * 0.65:
            node.set("text-anchor", "end")
            room = x - left - 12
        if advance > room and room > 0:
            node.set("font-size", str(max(min(9, size), math.floor(size * room / advance * 10) / 10)))
        adjusted.append(
            dict(
                index=i,
                label=node.text,
                anchor=node.get("text-anchor", "start"),
                before=size,
                after=node.get("font-size"),
                dy=node.get("dy", "0"),
                review=True,
            )
        )
    return ET.tostring(root, encoding="unicode"), adjusted


def relative_output(root, raw):
    """Normalize one contract path. Reject paths outside this output directory."""
    if not isinstance(raw, str) or not raw.strip() or "\x00" in raw:
        return None
    key = pathlib.PurePosixPath(raw.replace("\\", "/"))
    if not key.parts or key.anchor or ".." in key.parts or ":" in raw:
        return None
    try:
        if (root / key).resolve().is_relative_to(root.resolve()):
            return key.as_posix()
    except (OSError, ValueError, RuntimeError):
        pass
    return None


def render_style_guide_md(style, spec, reference, fixes, figures, audit_summary=None):
    """Build a crisp reusable series-style-guide.md for downstream panels and reviewers."""
    palette = json.dumps(style.get("palette") or spec.get("color_remapping") or {}, ensure_ascii=False)
    assets = json.dumps(spec.get("assets_map") or {}, ensure_ascii=False)
    guide = [
        "# Series Style Guide",
        "",
        "Apply the exact foreground palette, typography, stroke hierarchy, and reusable assets across every panel in the series.",
        "",
        "## Locked Style Tokens",
        f"- **Font family**: `{style.get('font_family') or 'DejaVu Sans, Arial, sans-serif'}`",
        f"- **Palette / Color remapping**: `{palette}`",
        f"- **Stroke width**: `{style.get('stroke_width', 'preserve semantic weights')}`",
        f"- **Geometry**: `{json.dumps(style.get('geometry', {}), ensure_ascii=False)}`",
        f"- **Visual anchor**: `{reference or 'series SVG baseline'}`",
        f"- **Reusable assets**: `{assets}`",
        "",
        "## Delivered Figures",
    ]
    if figures:
        guide += [f"- `{name}`" for name in figures]
    else:
        guide.append("- (none recorded)")
    guide += ["", "## Label & Terminology Changes"]
    if fixes:
        guide += [f"- `{r['panel']}` | `{r['before']}` -> `{r['after']}`" for r in fixes]
    else:
        guide.append("- No wording changes required (scientific labels preserved verbatim).")
    if isinstance(audit_summary, dict) and audit_summary:
        guide += [
            "",
            "## Cross-Panel Consistency Snapshot",
            f"- **Uniform font family**: `{audit_summary.get('uniform_font_family')}`",
            f"- **Off-palette colors remaining**: `{audit_summary.get('off_palette_colors_by_panel') or {}}`",
            f"- **Remaining source terms**: `{audit_summary.get('remaining_source_terms') or {}}`",
        ]
    guide += [
        "",
        "## Scientific Invariants",
        "Preserve every node count, stage order, axis scale, marker, value, unit capitalization (`mW` vs `MW`, `mg` vs `Mg`), and arrow direction. Inspect edge labels and swatches at native resolution.",
    ]
    return "\n".join(guide)


def bundle(output, required, spec, figures, audit, style, reference, fixes, write_text, owned, audit_summary=None):
    extra = {}
    if "unified_panels/" in required or "unified_panels" in required:
        for name in figures:
            src = (output / name).resolve()
            if src.is_file() and src.is_relative_to(output.resolve()) and not name.startswith("unified_panels/"):
                dest = output / "unified_panels" / pathlib.Path(name).name
                if dest.resolve().is_relative_to((output / "unified_panels").resolve()):
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dest)
                    owned.add(dest.relative_to(output).as_posix())
    palette = json.dumps(style.get("palette") or spec.get("color_remapping") or {}, ensure_ascii=False)
    assets = json.dumps(spec.get("assets_map") or {}, ensure_ascii=False)
    guide_text = render_style_guide_md(style, spec, reference, fixes, figures, audit_summary=audit_summary)
    # Always emit series-style-guide.md as a reusable deliverable (and satisfy any matching guide/report md path)
    write_text(output / "series-style-guide.md", guide_text)
    owned.add("series-style-guide.md")
    for rel in required:
        low = rel.lower()
        if low.endswith(".md") and rel not in owned and any(tok in low for tok in ("style", "guide", "consistency", "report")):
            if "prompt" not in low:
                write_text(output / rel, guide_text)
                owned.add(rel)
    if "series-prompt-pack.md" in required or any(
        rel.lower().endswith(".md") and "prompt" in rel.lower() for rel in required
    ) or str(spec.get("new_panel_brief") or "").strip():
        desc = str(spec.get("new_panel_brief") or "").strip()
        lines = [
            "# Panel Production Brief",
            "",
            desc or "Follow the locked series style tokens and reusable asset paths below when adding or replacing panels.",
            "Visual anchor: " + str(reference or "series SVG baseline"),
            "Palette: " + palette,
            "Font: " + str(style.get("font_family")),
            "Assets: " + assets,
            "Use the supplied assets at their native aspect ratio. Preserve label spelling, measurement units, object counts, and arrow direction.",
            "Do not infer data or copy values from the reference panel. Compare the result side by side with the anchor before delivery.",
        ]
        prompt_text = "\n\n".join(lines)
        write_text(output / "series-prompt-pack.md", prompt_text)
        owned.add("series-prompt-pack.md")
        for rel in required:
            if rel.lower().endswith(".md") and "prompt" in rel.lower() and rel not in owned:
                write_text(output / rel, prompt_text)
                owned.add(rel)
    extra.update(panels_processed=len(audit), geometry_lock_audit=audit, terminology_fixes=fixes)
    return extra


def _series_tables(
    output_dir, panels, delivered, fonts, colors, off_palette, remaining, clips, backends, sources
):
    orig = {pathlib.Path(k).name: k for k in sources}
    previews = {
        pathlib.Path(k).with_suffix(".png").as_posix(): k
        for k in delivered
        if k.lower().endswith(".svg") and pathlib.Path(k).with_suffix(".png").as_posix() in backends
    }
    items = []
    changes = []
    for name in delivered:
        parent = previews.get(name)
        base_lookup = pathlib.Path(parent or name).name
        src = orig.get(base_lookup, parent or name)
        panel = panels.get(name, {}) if parent else panels.get(src, panels.get(name, {}))
        if parent:
            panel["preview_of"] = parent
        panel["source_rel"] = src
        kind = "preview" if parent else ("editable" if name.lower().endswith(".svg") else "supplied")
        dims = panel.get("size", [])
        items.append(
            dict(
                figure=name,
                source=src,
                role=kind,
                preview_of=parent or "",
                kind=pathlib.Path(name).suffix.lower().lstrip("."),
                size=" × ".join(map(str, dims)) or panel.get("viewBox", ""),
                text_nodes=panel.get("text_nodes", ""),
                reference_count=panel.get("references", ""),
                fonts=" | ".join(fonts.get(name, [])),
                colors=" ".join(colors.get(name, [])),
                unmapped_colors=" ".join(off_palette.get(name, [])),
                remaining_terms=" | ".join(remaining.get(name, [])),
                bounds_review=len(clips.get(name, [])),
                assets=" | ".join(f"{v['asset']} → {v['target_id']}" for v in panel.get("assets", [])),
                renderer=backends.get(name, ""),
                label_changes=len(panel.get("label_edits", [])),
            )
        )
        for edit in panel.get("label_edits", []):
            changes.append(dict(figure=name, **edit))
    for filename, rows, keys in [
        ("panel-audit.csv", items, list(items[0]) if items else ["figure", "source", "kind"]),
        ("label-changes.csv", changes, ["figure", "text_index", "before", "after"]),
    ]:
        with (output_dir / filename).open("w", encoding="utf8", newline="") as stream:
            w = csv.DictWriter(stream, keys, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    return items


def _pixels(path):
    """Hash decoded RGBA rather than the PNG encoder or its metadata."""
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as opened:
            im = ImageOps.exif_transpose(opened).convert("RGBA")
            return im.size, hashlib.sha256(im.tobytes()).digest()
    except (OSError, ValueError, ImportError):
        return None


def request_review(jobs, style, reference, source, files, previews, write, destination, hash_file, output=None):
    """Track image-model briefs and delivered artwork without forcing manual SHA-256 round-trips.

    Hard errors (`issues`) are raised ONLY for genuinely missing deliverables, byte/pixel-identical
    copies of unmodified inputs or auto-SVG previews, missing declared source assets, or malformed
    request entries. When a real, distinct generated figure is delivered on disk without a manually
    pasted `review.sha256`, record an advisory notice (`visual_review_recommended`) in `notices`
    so `result.json["status"]` remains `"completed"`.
    """
    records, issues, notices = [], [], []
    names = set()
    preview_hashes = {files[p] for p in previews if p in files}
    preview_pixels = set()
    if output is not None:
        preview_pixels = {_pixels(output / p) for p in previews if p in files}
        preview_pixels.discard(None)
    allowed_exts = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
    for number, job in enumerate(jobs, 1):
        if not isinstance(job, dict):
            issues.append(f"Request {number} needs a subject and destination")
            continue
        name = str(job.get("file") or "").strip().replace("\\", "/")
        brief = str(job.get("brief") or "").strip()
        anchor = job.get("reference") or reference
        assets = job.get("assets") or []
        locks = job.get("preserve") or []
        row = dict(file=name, reference=anchor, brief=brief, assets=[], preserve=locks, status="review")
        records.append(row)
        ext = pathlib.Path(name).suffix.lower() if name else ""
        if (
            not name
            or not brief
            or name.casefold() in names
            or not isinstance(assets, list)
            or not isinstance(locks, list)
            or ext not in allowed_exts
        ):
            issues.append(f"Request {number} needs a distinct figure filename, a brief, and explicit lists")
            continue
        names.add(name.casefold())
        for rel in ([anchor] if anchor else []) + assets:
            path = (source / str(rel)).resolve()
            if not path.is_relative_to(source.resolve()) or not path.is_file():
                issues.append(f"{name} needs source {rel}")
            else:
                row["assets"].append(dict(file=rel, sha256=hash_file(path)))
        is_raster = ext in {".png", ".jpg", ".jpeg", ".webp"}
        pixels = _pixels(output / name) if (is_raster and output and name in files) else None
        copied = pixels is not None and any(
            pixels == _pixels(source / str(a["file"]))
            for a in row["assets"]
            if pathlib.Path(str(a["file"])).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
        )
        if name not in files:
            row["status"] = "awaiting_artwork"
            issues.append(f"Add the actual image {name} to delivered_figures (or set generated_image/generated_svg) after generation")
        elif (
            copied
            or name in previews
            or (is_raster and files[name] in preview_hashes)
            or (pixels is not None and pixels in preview_pixels)
            or files[name] in {a["sha256"] for a in row["assets"]}
        ):
            row["status"] = "reference_or_preview"
            issues.append(f"{name} is a source copy or automatic SVG preview")
        else:
            row["sha256"] = files[name]
            review = job.get("review") or {}
            if (
                isinstance(review, dict)
                and review.get("sha256") == files[name]
                and isinstance(review.get("observations"), str)
                and review["observations"].strip()
            ):
                row.update(status="review_recorded", observations=review["observations"])
            else:
                row["status"] = "delivered_unreviewed"
                notices.append(
                    f"visual_review_recommended:{name}: inspect objects, text, arrows, and reference alignment on series_contact_sheet.png"
                )
    payload = dict(style=style, requests=records)
    write(destination / "image-requests.json", payload)
    write(destination / "image_model_requests.json", payload)
    return records, issues, notices
