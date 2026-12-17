#!/usr/bin/env python3
"""v4.0.0 upgrade tests for figure-series-style-unifier:
- Defanged self-sabotage gates (no manual review.sha256 blocking, unused binding/panel/check -> warnings only)
- Flat & nested output_contract path alignment (e.g. figures/series_a.svg)
- Auto-detection of missing required figures + image_model_requests.json + generated_image/svg backfill
- Swatch-annotated series_contact_sheet.png + reusable style_config.json & series-style-guide.md
- Contract field aliases + hsl/rgba color normalization + nested style.json bridging.
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import json
import pathlib
import subprocess
import tempfile
import unittest

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent
ENGINE = SKILL_DIR / "scripts" / "series_style_engine.py"
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import series_style_engine as engine


class TestSeriesV4Upgrades(unittest.TestCase):
    def test_nested_contract_paths_missing_fig_discovery_and_nonblocking_image_request(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError as exc:
            raise RuntimeError("Install Pillow to run this test") from exc
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            inp, work, out = root / "in", root / "work", root / "out"
            (inp / "series").mkdir(parents=True)
            (inp / "assets").mkdir(parents=True)
            # Reference raster & icon asset
            ref_img = Image.new("RGB", (300, 180), "#ffffff")
            ImageDraw.Draw(ref_img).rectangle([20, 20, 120, 120], fill="#0072B2")
            ref_img.save(inp / "series" / "ref_anchor.png")
            (inp / "assets" / "tube.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" fill="#0072B2"/></svg>',
                encoding="utf-8",
            )
            (inp / "series" / "series_a.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="260" height="120" viewBox="0 0 260 120">'
                '<rect width="260" height="120" fill="#ffffff"/>'
                '<rect id="slot_tube" x="15" y="25" width="32" height="32" fill="#cccccc"/>'
                '<rect x="70" y="25" width="150" height="40" fill="hsl(0, 100%, 50%)"/>'
                '<text x="80" y="50" font-family="Times">OldTerm 5 mW</text></svg>',
                encoding="utf-8",
            )
            (inp / "style.json").write_text(
                json.dumps({
                    "typography": {"font_family": "DejaVu Sans"},
                    "palette": {"primary": "#0072B2", "secondary": "#D55E00", "background": "#FFFFFF"},
                    "geometry": {"stroke_width_px": 2.0},
                }),
                encoding="utf-8",
            )
            (inp / "terms.csv").write_text("canonical_term,deprecated_variants\nCanonicalTerm,OldTerm\n", encoding="utf-8")
            case_obj = {
                "case_id": "G01_V4_NESTED",
                "output_contract": {
                    "required_files": [
                        "figures/series_a.svg",
                        "figures/series_a.png",
                        "figures/series_c.png",
                        "style_config.json",
                        "asset_mapping.json",
                        "consistency_report.json",
                        "series-style-guide.md",
                    ],
                    "required_fields": ["figures", "svg_files", "png_files", "style_config_path", "summary"],
                },
            }
            (inp / "case.json").write_text(json.dumps(case_obj), encoding="utf-8")

            # 1) init auto-detects nested style.json and missing required figure figures/series_c.png
            r1 = subprocess.run(
                [sys.executable, "-B", str(ENGINE), "init", "--case", str(inp / "case.json"), "--input", str(inp), "--work", str(work), "--output", str(out)],
                capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            self.assertLessEqual(len(r1.stdout.splitlines()), 40)
            idx = json.loads((work / "material-index.json").read_text(encoding="utf-8"))
            self.assertEqual(idx["missing_required_figures"], ["figures/series_c.png"])
            self.assertEqual(idx["main_svgs_detected"], ["series/series_a.svg"])
            self.assertEqual(idx["style_detected"]["font_family"], "DejaVu Sans")
            self.assertEqual(idx["style_detected"]["primary_color"], "#0072B2")
            self.assertTrue((work / "image_model_requests.json").is_file())

            # 2) Simulate host image-gen creating a distinct image in work/gen_series_c.png (WITHOUT manual review.sha256!)
            gen_c = work / "gen_series_c.png"
            im_c = Image.new("RGB", (300, 180), "#ffffff")
            dr = ImageDraw.Draw(im_c)
            dr.rectangle([20, 20, 120, 120], fill="#0072B2")
            dr.rectangle([150, 40, 260, 130], fill="#D55E00")
            im_c.save(gen_c)

            starter = json.loads((work / "series-spec.starter.json").read_text(encoding="utf-8"))
            starter["color_remapping"] = {"#ff0000": "#D55E00"}
            starter["asset_bindings"] = {
                "series/series_a.svg": [{"target_id": "slot_tube", "asset": "assets/tube.svg"}],
                # Deliberately include unused binding, unused protected panel, and unmatched raster_check -> MUST be warnings ONLY!
                "series/non_target.svg": [{"target_id": "x", "asset": "assets/tube.svg"}],
            }
            starter["protected_by_file"] = {
                "series/series_a.svg": ["5 mW"],
                "series/non_target.svg": ["99 mg"],
            }
            starter["raster_checks"] = {"unmatched_panel.png": {"size": [100, 100]}}
            starter["image_requests"][0]["generated_image"] = "gen_series_c.png"
            starter["result_extra"] = {"custom_note": "v4_ok"}
            spec_p = work / "series-spec.json"
            spec_p.write_text(json.dumps(starter, indent=2), encoding="utf-8")

            r2 = subprocess.run(
                [sys.executable, "-B", str(ENGINE), "build", "--spec", str(spec_p), "--case", str(inp / "case.json"), "--input", str(inp), "--work", str(work), "--output", str(out), "--strict"],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertLessEqual(len(r2.stdout.splitlines()), 40)

            res = json.loads((out / "result.json").read_text(encoding="utf-8"))
            val = json.loads((out / "validation.json").read_text(encoding="utf-8"))
            self.assertEqual(res["status"], "completed")
            self.assertEqual(val["errors"], [])
            # Verify defanged items appear as warnings, NOT errors
            w_joined = "\n".join(val["warnings"])
            self.assertIn("visual_review_recommended", w_joined)
            self.assertIn("unused_binding", w_joined)
            self.assertIn("unchecked_panel", w_joined)
            self.assertIn("raster_check_without_matching_figure", w_joined)

            # Verify nested output_contract files & aliases all landed cleanly
            for rel in (
                "figures/series_a.svg",
                "figures/series_a.png",
                "figures/series_c.png",
                "style_config.json",
                "asset_mapping.json",
                "consistency_report.json",
                "series-style-guide.md",
                "series_contact_sheet.png",
            ):
                self.assertTrue((out / rel).is_file(), f"missing expected output: {rel}")

            svg_out = (out / "figures" / "series_a.svg").read_text(encoding="utf-8")
            self.assertIn("#D55E00", svg_out)
            self.assertIn("CanonicalTerm 5 mW", svg_out)
            self.assertEqual(res["custom_note"], "v4_ok")
            self.assertIn("figures/series_a.svg", res["svg_files"])
            self.assertIn("figures/series_c.png", res["png_files"])
            self.assertEqual(res["style_config_path"], "style_config.json")
            self.assertTrue(bool(res["summary"]))

            # Contact sheet rendered with swatch strip and both panels
            with Image.open(out / "series_contact_sheet.png") as cs:
                self.assertGreater(cs.width, 300)
                self.assertGreater(cs.height, 180)

            rv = subprocess.run(
                [sys.executable, "-B", str(out / "verify_series_style.py"), str(out), "--input-dir", str(inp)],
                capture_output=True, text=True,
            )
            self.assertEqual(rv.returncode, 0, rv.stdout + rv.stderr)

    def test_copied_source_still_rejected_in_image_request(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError as exc:
            raise RuntimeError("Install Pillow to run this test") from exc
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            inp, work, out = root / "in", root / "work", root / "out"
            inp.mkdir(); work.mkdir(); out.mkdir()
            ref = Image.new("RGB", (120, 80), "#ffffff")
            ImageDraw.Draw(ref).rectangle([10, 10, 60, 60], fill="#0072B2")
            ref.save(inp / "ref.png")
            ref.save(out / "new_panel.png")
            (inp / "case.json").write_text(json.dumps({"case_id": "G01_COPY"}), encoding="utf-8")
            spec = {
                "case_id": "G01_COPY",
                "style_tokens": {"font_family": "DejaVu Sans"},
                "target_svgs": [],
                "reference_raster": "ref.png",
                "delivered_figures": ["new_panel.png"],
                "image_requests": [{"file": "new_panel.png", "reference": "ref.png", "brief": "Generate new panel", "assets": [], "preserve": []}],
            }
            sp = work / "spec.json"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-B", str(ENGINE), "build", "--spec", str(sp), "--case", str(inp / "case.json"), "--input", str(inp), "--work", str(work), "--output", str(out), "--strict"],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 1)
            val = json.loads((out / "validation.json").read_text(encoding="utf-8"))
            self.assertTrue(any("source copy or automatic SVG preview" in e for e in val["errors"]))

    def test_rgba_and_hsl_color_normalization(self):
        self.assertEqual(engine._norm_color("rgba(0, 114, 178, 1)"), "#0072b2")
        self.assertEqual(engine._norm_color("hsl(0, 100%, 50%)"), "#ff0000")
        self.assertEqual(engine._norm_color("hsl(120, 100%, 25%)"), "#008000")


if __name__ == "__main__":
    unittest.main()
