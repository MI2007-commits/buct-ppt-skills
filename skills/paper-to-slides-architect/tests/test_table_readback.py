"""CSV windows and native table verification after saving the presentation."""
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from pptx import Presentation
except ImportError as exc:
    raise RuntimeError("Native table checks require python-pptx") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import native_deck as nd
import ppt_engine as engine


class NativeTables(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "study.pptx"
        self.csv = self.root / "data.csv"
        self.csv.write_text("ID,Mass,Group\n" + "".join(
            f'{i},{i}.00 mg,"Group, {i}"\n' for i in range(1, 11)), encoding="utf-8-sig")
        self.cfg = {"source_rel": "data.csv", "columns": ["Group", "Mass"]}

    def build(self, configs):
        self.spec = dict(mode="from_template", slides=[
            dict(slide_number=i, title="Study", layout_index=1, table=cfg)
            for i, cfg in enumerate(configs, 1)])
        engine._build_pptx_deck(self.path, self.spec, self.root, strict=True)
        return engine.audit_deck(self.path, self.spec, self.root, {})

    def test_continuation_and_tamper_detection(self):
        audit = self.build([self.cfg, dict(self.cfg, row_start=9)])
        first, last = [p["table_readback"] for p in audit["pages"]]
        self.assertTrue(first["verified"] and last["verified"])
        self.assertEqual(list(engine._table_window_warnings(audit["pages"])), [])
        self.assertIn("row_start=9", next(engine._table_window_warnings(audit["pages"][:1])))
        self.assertEqual((first["row_end"], first["remaining_rows"]), (8, 2))
        self.assertEqual((last["row_start"], last["row_end"], last["checked_cells"]), (9, 10, 6))
        deck = Presentation(str(self.path))
        table = next(sh.table for sh in deck.slides[1].shapes if sh.has_table)
        self.assertEqual(table.cell(1, 0).text, "Group, 9")
        self.assertEqual(table.cell(1, 1).text, "9.00\u00a0mg")
        table.cell(1, 1).text = "9 mg"
        deck.save(str(self.path))
        proof = engine.audit_deck(self.path, self.spec, self.root, {})["pages"][1]["table_readback"]
        self.assertFalse(proof["verified"])
        self.assertEqual(proof["mismatched_cells"], [[1, 1]])

    def test_gaps_are_not_hidden_by_an_unrelated_table(self):
        pages = self.build([self.cfg, dict(self.cfg, row_start=10),
                            dict(self.cfg, columns=["ID"], row_start=9)])["pages"]
        notices = list(engine._table_window_warnings(pages))
        self.assertEqual(len(notices), 1)
        self.assertIn("missing table records 9–9", notices[0])

    def test_reject_ambiguous_or_missing_columns_and_bad_windows(self):
        for extra in ({"columns": ["Mass", "Mass"]}, {"columns": ["mass"]},
                      {"max_rows": 0}, {"row_start": True}, {"row_start": 11}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                nd.table_content(self.root, dict(self.cfg, **extra))
        for text in ("Group,Mass,Group\nA,10,B\n", "Group,Mass\nA\n", "Group,Mass\nA,10,20\n"):
            self.csv.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                nd.table_content(self.root, self.cfg)

    def test_tsv_and_inline_cells(self):
        (self.root / "x.tsv").write_text("ID\tReading\nA\t≤3.0\nB\t−1.00\n", encoding="utf-8")
        pages = self.build([dict(source_rel="x.tsv", row_start=2, max_rows=1),
                            [["Label", "Mass"], ["**A**", "10 mg"]]])["pages"]
        self.assertTrue(all(p["table_readback"]["verified"] for p in pages))
        self.assertEqual(pages[0]["table_readback"]["columns"], ["ID", "Reading"])

    def test_missing_table_reported_in_non_strict_audit(self):
        self.spec = dict(mode="from_template", slides=[
            dict(slide_number=1, title="Study", layout_index=1,
                 table=dict(self.cfg, columns=["invalid"]))])
        engine._build_pptx_deck(self.path, self.spec, self.root, strict=False)
        audit = engine.audit_deck(self.path, self.spec, self.root, {})
        self.assertFalse(audit["pages"][0]["table_readback"]["verified"])
        self.assertTrue(any("table columns" in issue for issue in audit["issues"]))
