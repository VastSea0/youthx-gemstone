"""Independent mask checks. Geometric truth never enters scan()."""

import unittest
import cv2 as cv
import numpy as np
from evaluation import match
from optics import _surface, geometry, render
from surface_scan import scan
from server import Lab


def edge_test(n=12, res=960):
    cloth = miss = leak = fp = hits = 0
    for i in range(n):
        p = dict(
            res=res,
            height=175,
            focus=175,
            width=[100, 125, 150][i % 3],
            substrate=[10, 18, 30][(i // 3) % 3],
            angle=[-7, 0, 7, 2][i % 4],
            light=[0.65, 1, 1.25][(i // 4) % 3],
            camX=(i % 5) - 2,
        )
        lateral = (i % 7) - 3
        mm = geometry(p)[2]
        marks = [
            dict(
                id=j, y=sign * (p["width"] / 2 - 2), x=sign * 12, kind="spot", size=0.5
            )
            for j, sign in enumerate((-1, 1))
        ]
        im, truth = render(p, marks, 0, lateral, 10, 0, 6000 + i * 2)
        assert len(truth) == 2, "Both marks must be visible"
        result, mask = scan(im, mm)
        u = next(_surface(p, 0, lateral, 10, 0))
        ref = np.abs(u) <= p["width"] / 2
        cloth += np.count_nonzero(ref)
        miss += np.count_nonzero(ref & (mask == 0))
        leak += np.count_nonzero(~ref & (mask > 0))
        q = match(truth, result["boxes"], mm)
        hits += q["tp"]
        fp += q["fp"]
    return dict(pixels=cloth, miss=miss, leak=leak, hits=hits, fp=fp)


class SurfaceTests(unittest.TestCase):
    def test_edges(self):
        r = edge_test()
        self.assertLess((r["miss"] + r["leak"]) / r["pixels"], 0.004)
        self.assertEqual(r["leak"], 0)
        self.assertEqual(r["fp"], 0)
        self.assertEqual(r["hits"], 24)

    def test_plate_and_internal_hole(self):
        im = np.full((360, 640, 3), 18, np.uint8)
        im[:, 120:490] = (170, 190, 201)
        cv.circle(im, (150, 160), 13, (18, 18, 18), -1)
        cv.circle(im, (450, 170), 13, (14, 16, 17), -1)
        cv.circle(im, (61, 158), 7, (0, 0, 0), -1)
        r, m = scan(im, 0.15)
        self.assertEqual(m[160, 150], 255)
        self.assertFalse(m[:, 0:119].any())
        self.assertCountEqual(r["kinds"], ["hole", "paint"])
        self.assertFalse(r["clipped"])

    def test_no_fabric(self):
        r, m = scan(np.zeros((360, 640, 3), np.uint8), 0.1)
        self.assertFalse(m.any())
        self.assertFalse(r["boxes"])
        self.assertEqual(r["label"], "Kumaş seçilemedi")

    def test_bare_plate_under_strong_lights(self):
        for substrate in [55, 80]:
            for jpeg in [85, 100]:
                p = dict(
                    res=960,
                    height=150,
                    focus=150,
                    camX=200,
                    width=145,
                    substrate=substrate,
                    light=1.3,
                    noise=1.6,
                    jpeg=jpeg,
                )
                im, _ = render(p, [], 0, 0, 10, 0, 17)
                r, m = scan(im, geometry(p)[2])
                self.assertEqual(r["label"], "Kumaş seçilemedi")
                self.assertFalse(m.any())

    def test_dim_fabric(self):
        for res in (640, 960, 1920):
            p = dict(
                res=res,
                height=130,
                focus=130,
                width=145,
                light=0.35,
                noise=1.6,
                jpeg=85,
            )
            im, _ = render(p, [], 0, 0, 10, 0, 17)
            r, m = scan(im, geometry(p)[2])
            self.assertGreater(r["fraction"], 0.99)
            self.assertFalse(r["items"])

    def test_neutral(self):
        im = np.full((360, 640, 3), 170, np.uint8)
        im[80:110, 120:150] = 16
        r, _ = scan(im, 0.15)
        self.assertEqual(r["kinds"], ["unknown"])
        self.assertTrue(r["clipped"])

    def test_live(self):
        p = dict(res=1920, height=150, focus=150, algorithm="Tam yüzey", seed=42)
        q = dict(p=p, dt=0.1, defects=[])
        lab = Lab()
        self.assertFalse(lab.tick(q)["result"]["stop"])
        q["defects"] = [dict(id=1, kind="spot", x=3, y=71, size=0.3)]
        r = lab.tick(q)["result"]
        self.assertTrue(r["stop"])
        self.assertEqual(r["metrics"]["tp"], 1)
        self.assertEqual(len(r["surface"]["spots"]), 1)


if __name__ == "__main__":
    print(edge_test(36, 1920))
