"""The prompt, review targets and fallback typesetter must agree on line order."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import label_fix_guard as guard
import typeset


class LanguageOrderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.label = dict(label_id="L1", original_text="Guage", target_zh="仪表 (mV)",
                          target_en="Gauge (mV)", box=[10, 10, 280, 100])
        self.spec = dict(requested_language_mode="en_zh", labels=[self.label])

    def test_order_reaches_prompt_and_repair_matching(self):
        cfg, out = self.root / "labels.json", self.root / "edit.txt"
        cfg.write_text(json.dumps(self.spec), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(guard.main(["prompt", "--spec", str(cfg), "--out", str(out)]), 0)
        self.assertIn('Line 1: "Gauge (mV)" | Line 2: "仪表 (mV)"', out.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(out.with_suffix(".meta.json").read_text(encoding="utf-8"))["bilingual_order"], "en-zh")
        job = typeset.ordered_spec(self.spec)["labels"][0]
        typeset.check_language(job, "bilingual")
        self.assertTrue(guard._is_label_passed(job, dict(exact_match=True, observed_text="Gauge (mV)\n仪表 (mV)")))
        self.assertFalse(guard._is_label_passed(job, dict(exact_match=True, observed_text="仪表 (mV)\nGauge (mV)")))
        self.assertNotIn("display_text", self.label)

    def test_aliases_and_authorized_secondary_preserve_symbols(self):
        label = dict(expected_text="粒径 10 μm", original_text="size: 10 um", approved_secondary="Size 10 μm")
        for mode, first in (("zh-en", "粒径 10 μm"), ("en-zh", "Size 10 μm")):
            spec = dict(requested_language_mode="bilingual", bilingual_order=mode, labels=[label])
            resolved = typeset.ordered_spec(spec)
            self.assertEqual(resolved, typeset.ordered_spec(resolved))
            job = resolved["labels"][0]
            self.assertEqual(job["display_text"].splitlines()[0], first)
            typeset.check_language(job, "bilingual")

    def test_order_conflicts_are_not_silently_rewritten(self):
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            typeset.ordered_spec(dict(self.spec, bilingual_order="zh-en"))
        with self.assertRaisesRegex(ValueError, "line order"):
            typeset.ordered_spec(dict(self.spec, labels=[dict(self.label, display_text="仪表 (mV)\nGauge (mV)")]))
        with self.assertRaisesRegex(ValueError, "approved text"):
            typeset.ordered_spec(dict(self.spec, labels=[dict(self.label, approved_secondary="Gauge (V)")]))

    def test_shared_symbols_and_deletion_are_not_duplicated(self):
        labels = [dict(expected_text="CO₂", shared_label_reason="molecular formula"),
                  dict(expected_text="", action="delete")]
        normalized = typeset.ordered_spec(dict(self.spec, labels=labels))
        self.assertEqual(normalized["labels"], labels)
        for job in normalized["labels"]:
            typeset.check_language(job, normalized["requested_language_mode"])
