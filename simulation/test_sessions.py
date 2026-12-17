import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from server import Lab, replay
from evaluation import match, Track
from bench import sample


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.lab = Lab()
        self.p = dict(res=320, seed=7)
        self.d = dict(id=1, kind="hole", x=0, y=0, size=5)
        self.q = dict(dt=0.1, p=self.p, defects=[self.d])

    def test_dropout_and_freeze(self):
        self.p.update(direction=1, dropEvery=2)
        first = self.lab.tick(self.q)
        self.assertNotIn("image", self.lab.tick(self.q))
        self.p["freeze"] = 1
        frozen = self.lab.tick(self.q)
        self.assertEqual(first["image"], frozen["image"])
        self.assertGreater(frozen["state"]["x"], first["state"]["x"])
        self.p.update(offline=1)
        self.assertNotIn("image", self.lab.tick(self.q))
        self.p.update(offline=0, freeze=0, dropEvery=0)
        self.assertNotEqual(first["image"], self.lab.tick(self.q)["image"])

    def test_gemstone_replay(self):
        with tempfile.TemporaryDirectory() as tmp, patch("server.RUNS", Path(tmp)):
            self.p.update(gemstone=1, direction=1, speed=5)
            self.q["record"] = "example"
            self.assertIsNone(self.lab.tick(self.q)["result"])
            self.q.update(dt=1.1, defects=[])
            d = self.lab.tick(self.q)
            self.assertLess(d["result"]["time"], d["capture"])
            self.assertEqual(d["truth"], [])
            self.assertEqual(d["analysis"]["truth"][0]["id"], 1)
            saved = replay(dict(id="example", index=1, p=self.p))
            self.assertEqual(
                saved["result"]["model"]["scores"], d["result"]["model"]["scores"]
            )
            self.q.update(reset=True)
            self.lab.tick(self.q)
            self.assertEqual(replay(dict(id="example", index=0))["total"], 3)

    def test_one_to_one(self):
        a = dict(id=1, kind="paint", box=[1, 1, 2, 2])
        self.assertEqual(match([a, a], [a["box"]], 0.1)["tp"], 1)
        self.assertEqual(match([a], [a["box"]], 0.1, classes=["hole"])["tp"], 0)

    def test_reentry(self):
        tracker = Track()
        d = dict(self.d, box=[0, 0, 10, 10])
        for i in range(6):
            seen = [d] if i != 3 else []
            tracker.observe([d], i, seen)
            tracker.evaluate(
                i,
                seen,
                dict(
                    boxes=[v["box"] for v in seen], kinds=["hole"], roi=[0, 0, 100, 100]
                ),
                0.1,
            )
        self.assertEqual(tracker.snapshot()["detected"], 1)
        self.assertEqual(tracker.items[1]["hits"], 5)

    def test_independent_seeds(self):
        def group(cal):
            return {sample(i, 42, "mixed", cal)["seed"] for i in range(500)}

        self.assertFalse(group(True) & group(False))
