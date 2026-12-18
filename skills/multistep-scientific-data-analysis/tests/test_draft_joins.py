"""Draft selection, exact-key suggestions and executable report bindings."""

import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pipeline_engine as engine


class DraftTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.src, self.work, self.out = root / "in", root / "work", root / "out"
        self.src.mkdir()
        (self.src / "case.json").write_text('{"case_id":"draft"}', encoding="utf-8")
        self.dirs = ["--input", str(self.src), "--work", str(self.work), "--output", str(self.out)]

    def draft(self, *extra):
        args = engine.build_parser().parse_args(["init", *self.dirs, *extra])
        with patch.object(engine, "try_import_optional", return_value=None), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(engine.cmd_init(args), 0)
        self.plan = json.loads((self.work / "pipeline-spec.starter.json").read_text(encoding="utf-8"))
        inv = json.loads((self.work / "data-inventory.json").read_text(encoding="utf-8"))
        return inv["join_candidates"]

    def test_exact_key_suggestion_is_opt_in_and_preserves_row_grain(self):
        (self.src / "arms.csv").write_text("patient_id,arm\n001,X\n002,Y\n003,Z\n", encoding="utf-8")
        (self.src / "values.csv").write_text(
            "patient_id,y\n001,8\n001,7\n002,6\n1,3\n", encoding="utf-8")
        row, = self.draft()
        self.assertEqual(self.plan["primary_source"]["file"], "values.csv")
        self.assertEqual(self.plan["analyses"], [dict(id="A1", type="describe", columns=["y"])])
        self.assertFalse(any(s["op"] == "left_join" for s in self.plan["cleaning_steps"]))
        self.assertEqual((row["matched_rows"], row["unmatched_rows"], row["unused_right_keys"]), (3, 1, 1))
        self.assertEqual(row["step"]["validate"], "many_to_one")
        self.plan["cleaning_steps"].append(dict(row["step"], allow_unmatched=True))
        spec = self.work / "reviewed.json"
        spec.write_text(json.dumps(self.plan), encoding="utf-8")
        args = engine.build_parser().parse_args(["run", *self.dirs, "--spec", str(spec),
            "--report-template", str(self.work / "report-template.starter.md")])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(engine.cmd_run(args), 0)
        with (self.out / "cleaned_data.csv").open(encoding="utf-8-sig", newline="") as f:
            self.assertEqual([r["arm"] for r in csv.DictReader(f)], ["X", "X", "Y", ""])
        audit = json.loads((self.out / "join-audit.json").read_text(encoding="utf-8"))
        self.assertEqual(audit[0]["matched"], 3)
        self.assertNotIn("{{", (self.out / "analysis-report.md").read_text(encoding="utf-8"))

    def test_ambiguous_or_disjoint_keys_offer_no_executable_step(self):
        (self.src / "main.csv").write_text("id,y\n01,1\n02,2\n03,3\n", encoding="utf-8")
        (self.src / "bad.csv").write_text("id,tag\n01,B\n01,C\n,none\n", encoding="utf-8")
        (self.src / "other.csv").write_text("id,arm\n1,X\n2,Y\n", encoding="utf-8")
        bad, other = self.draft("--primary-file", "main.csv")
        self.assertEqual((bad["duplicate_right_keys"], bad["missing_right_keys"]), (1, 1))
        self.assertEqual(other["matched_rows"], 0)
        self.assertTrue(all("step" not in c for c in (bad, other)))
        self.assertEqual(self.plan["cleaning_steps"], [])
        with self.assertRaises(ValueError):
            self.draft("--primary-file", "../missing.csv")

    def test_wide_outcome_binding_and_group_sample_validity(self):
        cols = ["x" + str(i) for i in range(19)]
        rows = [",".join(["batchID", "group", *cols, "outcome"])]
        for i, y in enumerate(["10", "12", "15", "NA"]):
            rows.append(",".join([str(400+i), "AB"[i//2], *["2"]*len(cols), y]))
        (self.src / "wide.csv").write_text("\n".join(rows), encoding="utf-8")
        self.draft()
        analysis, = self.plan["analyses"]
        self.assertEqual(analysis["type"], "describe")
        self.assertEqual(len(analysis["columns"]), 16)
        self.assertIn("outcome", analysis["columns"])
        self.assertNotIn("batchID", analysis["columns"])
        self.assertNotIn("A2.", (self.work / "report-template.starter.md").read_text(encoding="utf-8"))

    def test_keys_only_never_become_a_quantitative_outcome(self):
        (self.src / "ids.csv").write_text("object_id,样本编号\n1,10\n2,20\n3,30\n", encoding="utf-8")
        self.draft()
        self.assertEqual(self.plan["analyses"], [])
        self.assertEqual(self.plan["cleaning_steps"], [])
