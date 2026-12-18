"""Exercise nested manifests through init, binding, export and count reconciliation."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import series_style_engine as engine

ICON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8" fill="#0072B2"/></svg>'
PANEL = ('<svg xmlns="http://www.w3.org/2000/svg" width="480" height="200" viewBox="0 0 480 200">'
         '<g><rect x="10" y="10" width="40" height="40" fill="#0072B2"/>'
         '<text x="10" y="85">取样</text></g></svg>')


class AssetMaps(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.src, self.work, self.out = root / "input", root / "work", root / "out"
        self.maps = self.src / "assets"
        self.maps.mkdir(parents=True)
        (self.maps / "series_a.svg").write_text(ICON, encoding="utf-8")
        (self.src / "series_a.svg").write_text(PANEL, encoding="utf-8")
        (self.src / "case.json").write_text('{"case_id":"assets"}', encoding="utf-8")

    def test_map_relative_file_and_chinese_alias_survive_build_and_export(self):
        cfg = dict(assets_map=dict(
            assets=[{"asset_id": "tube", "source": {"path": "series_a.svg"}, "aliases": "试管"}],
            stage_to_asset=[{"stage_id": "collect", "asset_id": "tube", "display_label": "取样"}],
            required_counts={"tube": {"series_a": 1}}))
        (self.maps / "assets_map.json").write_text(json.dumps(cfg), encoding="utf-8")
        args = ["--input", str(self.src), "--work", str(self.work), "--output", str(self.out),
                "--case", str(self.src / "case.json")]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(engine.main(["init", *args]), 0)
            spec = self.work / "series-spec.starter.json"
            plan = json.loads(spec.read_text(encoding="utf-8"))
            self.assertEqual(plan["target_svgs"], ["series_a.svg"])
            self.assertEqual(plan["assets_map_path"], "assets/assets_map.json")
            plan["assets_map"]["assets_map"]["assets"][0]["aliases"] = ["试管", "Sample"]
            spec.write_text(json.dumps(plan), encoding="utf-8")
            self.assertEqual(engine.main(["build", *args, "--spec", str(spec), "--strict"]), 0)
        exported = json.loads((self.out / "asset_mapping.json").read_text(encoding="utf-8"))
        self.assertEqual(list(exported["assets"]), ["tube"])
        self.assertEqual(exported["assets"]["tube"]["file"], "assets/series_a.svg")
        self.assertTrue(exported["asset_count_audit"]["passed"])
        self.assertEqual(exported["asset_count_audit"]["counts_by_figure"]["series_a"], {"tube": 1})
        restored = engine._parse_assets_manifest(exported, self.src)
        self.assertEqual(restored["stage_to_asset"], {"collect": "tube"})
        self.assertIn("取样", restored["assets"]["tube"]["labels"])
        self.assertEqual(restored["required_counts"], {"tube": {"series_a": 1}})

    def test_duplicate_basenames_and_shared_alias_are_not_guessed(self):
        self.assertIsNone(engine._resolve_input_asset_path("missing/series_a.svg", self.src))
        (self.maps / "another.svg").write_text(ICON, encoding="utf-8")
        self.assertIsNone(engine._resolve_input_asset_path("../another.svg", self.src))
        data = {"assets": {"a": {"file": "assets/series_a.svg", "labels": ["取样"]},
                           "b": {"asset_path": "assets/another.svg", "labels": ["取样"]}}}
        manifest = engine._parse_assets_manifest(data, self.src)
        raw, facts = engine.auto_bind_assets(PANEL, manifest, self.src, {}, {})
        self.assertEqual((raw, facts), (PANEL, []))
        manifest["stage_to_asset"]["取样"] = "b"
        _, facts = engine.auto_bind_assets(PANEL, manifest, self.src, {}, {})
        self.assertEqual([f["asset_id"] for f in facts], ["b"])

    def test_missing_panel_and_renamed_symbols_are_counted(self):
        self.out.mkdir()
        (self.out / "a.svg").write_text('<svg><use href="#sym_tube_2"/></svg>', encoding="utf-8")
        audit = engine._audit_required_counts(["a.svg"], self.out, {"tube": {"a": 1, "b": 2}}, {},
                  {"a.svg": [{"asset_id": "tube", "symbol_id": "sym_tube_2"}]})
        self.assertFalse(audit["passed"])
        self.assertEqual(audit["mismatches"], [dict(figure="b", asset_id="tube", expected=2, actual=0)])
