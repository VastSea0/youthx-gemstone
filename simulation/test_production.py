import json
import unittest
from threading import Event
from types import SimpleNamespace

import cv2 as cv
import numpy as np
from PIL import Image

from optics import render
from production import MODEL, predict, detector
from youthx.black_spots import black_spots
from youthx.operator import CheckedFrame
from youthx.pair import PairDetector, patch_scores
from youthx.pair_review import PairReview


class Production(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.roi = (58, 8, 160, 164)
        cls.ref = PairDetector(MODEL, SimpleNamespace(roi=cls.roi), Event())

    def test_real_model_equivalence(self):
        x, y, w, h = self.roi
        for i, (kind, color, size) in enumerate(
            [
                ("clean", "black", 0),
                ("hole", "black", 6),
                ("spot", "black", 2),
                ("paint", "blue", 7),
                ("paint", "black", 5),
                ("object", "black", 10),
            ]
        ):
            with self.subTest(kind=kind, color=color):
                ds = (
                    []
                    if not size
                    else [dict(x=0, y=0, kind=kind, id=i, color=color, size=size)]
                )
                im, _ = render(dict(res=640), ds, 0, 0, 0, 0, 42)
                frame = CheckedFrame(
                    1,
                    0,
                    0,
                    "fabric",
                    [],
                    cv.resize(im, (320, 180), interpolation=cv.INTER_AREA)[
                        :, :, ::-1
                    ].copy(),
                )
                area = frame.pixels[y : y + h, x : x + w]
                rgb = Image.fromarray(area).resize((196, 196), Image.Resampling.BICUBIC)
                logits = self.ref.net.run(
                    None, {"rgb": np.asarray(rgb, np.float32).transpose(2, 0, 1)[None]}
                )[0]
                self.assertEqual(logits.shape, (14, 14, 4))
                self.ref.mode = "off"
                base = self.ref.predict(frame)
                self.ref.mode = "guard"
                self.ref.review = PairReview()
                guard = self.ref.predict(frame)
                for mode, decision in [
                    ("Original", base),
                    ("Guard", guard),
                    ("Shadow", base),
                ]:
                    out = predict(im, dict(algorithm=mode))
                    json.dumps(out, allow_nan=False)
                    np.testing.assert_array_equal(out["scores"], patch_scores(logits))
                    np.testing.assert_array_equal(out["heatmap"], logits)
                    self.assertEqual(out["roi"], [2 * k for k in self.roi])
                    self.assertEqual(
                        out["stop"],
                        bool(decision.hits or decision.error.startswith("DURDUR")),
                    )
                    self.assertEqual(
                        out["boxes"],
                        [
                            [
                                2 * r.left,
                                2 * r.top,
                                2 * (r.right - r.left),
                                2 * (r.bottom - r.top),
                            ]
                            for r in (hit.region for hit in decision.hits)
                        ],
                    )
                    for key, d in [("original", base), ("guard", guard)]:
                        expected = {
                            (True, False): "Delik",
                            (False, True): "Boya",
                            (True, True): "Delik + Boya",
                            (False, False): "Sağlam",
                        }[d.flags]
                        self.assertEqual(out[key], d.error or expected)
                    self.assertEqual(
                        out["spots"],
                        [
                            [
                                2 * (x + r.left),
                                2 * (y + r.top),
                                2 * (r.right - r.left),
                                2 * (r.bottom - r.top),
                            ]
                            for r in black_spots(area)
                        ],
                    )

    def test_real_spot_mapping(self):
        im = np.full((1080, 1920, 3), 190, "uint8")
        im[540:570, 960:990] = 19
        out = predict(im, {"algorithm": "Guard"})
        self.assertEqual(out["roi"], [348, 48, 960, 984])
        self.assertIn([960, 540, 30, 30], out["spots"])

    def test_precheck_abstains_without_scores(self):
        out = predict(np.zeros((180, 320, 3), "uint8"), {})
        self.assertEqual(out["scores"], [])
        self.assertEqual(out["onnxMs"], 0)
        self.assertEqual(out["original"], "Kumaşı kadraja alın")

    def test_roi_is_per_request(self):
        im = np.full((360, 640, 3), 180, "uint8")
        new = predict(im, dict(roiX=0, roiY=0, roiW=320, roiH=180))
        self.assertEqual(new["roi"], [0, 0, 640, 360])
        self.assertEqual(detector().station.roi, self.roi)
        with self.assertRaises(ValueError):
            predict(im, dict(roiW=320))

    def test_threshold_and_metadata_isolation(self):
        im = np.full((180, 320, 3), 180, "uint8")
        cfg = dict(holeThreshold=0.001, paintThreshold=0.99)
        baseline = predict(im, {})
        self.assertEqual(predict(im, cfg)["original"], "Delik")
        self.assertEqual(detector().thresholds.tolist(), [0.425, 0.5])
        other = predict(
            im, {"truth": "hole", "seed": 998, "defects": [dict(kind="paint")]}
        )
        for key in ("scores", "original", "guard", "spots", "boxes"):
            self.assertEqual(other[key], baseline[key])
