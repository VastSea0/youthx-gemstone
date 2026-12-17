"""Test the optional dual illumination path without actual hardware."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from auto_scan import evaluate, scenarios, save
from panel import confirm
from server import Lab, replay


class PanelTests(unittest.TestCase):
    def test_confused_scene(self):
        for case in list(scenarios(8119, 7))[1:3]:
            result = evaluate(dict(case, panel=True))
            self.assertTrue(result["correct"])
            self.assertIn("gain", result["items"][0])

    def test_no_light_is_not_negative_evidence(self):
        im = np.full((100, 100, 3), 180, np.uint8)
        result = dict(items=[], ms=0)
        confirm(im, im, result, im[:, :, 0])
        self.assertEqual(result["panel"], "Panel yanıtı yetersiz")

    def test_recorded_pair(self):
        with tempfile.TemporaryDirectory() as tmp, patch("server.RUNS", Path(tmp)):
            for gemstone in (0, 1):
                p = dict(
                    res=640,
                    seed=42,
                    height=150,
                    focus=150,
                    verifyPanel=1,
                    algorithm="Tam yüzey",
                    gemstone=gemstone,
                )
                lab = Lab()
                name = "pair" + str(gemstone)
                q = dict(
                    p=p,
                    dt=0.1,
                    defects=[dict(id=1, kind="hole", x=0, y=0, size=6)],
                    record=name,
                )
                lab.tick(q)
                data = lab.tick(dict(q, dt=1.1))
                actual = data["result"]["surface"]
                self.assertEqual(actual["kinds"], ["hole"])
                self.assertGreater(actual["items"][0]["gain"], 70)
                saved = replay(dict(id=name, index=1, p=p))["result"]["surface"]
                self.assertEqual(saved["items"], actual["items"])
                p["verifyPanel"] = 0
                self.assertNotIn(
                    "panel", replay(dict(id=name, index=1, p=p))["result"]["surface"]
                )

    def test_transient_file_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "README.md"
            replace = Path.replace
            calls = []

            def locked(path, dest):
                calls.append(path)
                if len(calls) == 1:
                    raise PermissionError
                return replace(path, dest)

            with patch.object(Path, "replace", locked):
                save(target, "test")
            self.assertEqual(target.read_text(), "test")
            self.assertEqual(len(calls), 2)
