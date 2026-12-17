"""Regression checks for colour cast and interrupted experiments."""

import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from auto_scan import evaluate, run, scenarios
from surface_scan import scan


class ScanLoopTests(unittest.TestCase):
    def test_warm_and_cool_cast(self):
        for wb in [0.88, 1.10]:
            with self.subTest(wb=wb):
                im = np.full((360, 640, 3), 30, dtype="f")
                im[:, 90:550] = (168, 185, 196)
                im[80:120, 110:150] = 30
                im[160:200, 425:465] *= 0.085
                im *= np.array([1 / wb, 1, wb])
                found, _ = scan(im.astype("uint8"), 0.15)
                self.assertCountEqual(found["kinds"], ["hole", "paint"])
                self.assertEqual(
                    next(d for d in found["items"] if d["kind"] == "hole")["box"][0],
                    110,
                )

    def test_compressed_black_paint_is_not_a_hole(self):
        cases = list(scenarios(1812, 24))
        self.assertTrue(evaluate(cases[1])["correct"])
        paint = evaluate(cases[2])
        self.assertEqual(paint["miss"], 0)
        self.assertNotIn("hole", [item["kind"] for item in paint["items"]])

    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch(
                "auto_scan.evaluate",
                side_effect=lambda c: dict(
                    kind=c["kind"], correct=True, fp=0, leak=0, lost=0, pixels=1, ms=1
                ),
            ) as evaluate:
                run(1812, 2, root)
                folder = next(root.iterdir())
                (folder / "complete.json").unlink()
                (folder / "001.json").unlink()
                evaluate.reset_mock()
                result = run(None, 2, root)
                self.assertEqual(evaluate.call_count, 4)
                self.assertEqual(result["correct"]["hole"], [2, 2])
                self.assertTrue((folder / "complete.json").exists())

    def test_matched_scenes(self):
        examples = list(scenarios(1812, 1))
        self.assertEqual(examples, list(scenarios(1812, 1)))
        self.assertNotEqual(examples, list(scenarios(1813, 1)))
        self.assertEqual(examples[1]["p"], examples[2]["p"])
        for attr in ("x", "y", "size"):
            self.assertEqual(
                examples[1]["defects"][0][attr], examples[2]["defects"][0][attr]
            )
