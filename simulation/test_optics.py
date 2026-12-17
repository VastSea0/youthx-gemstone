import unittest

import cv2 as cv
import numpy as np

from optics import geometry, placement, render


def frame(kind=None, size=8, x=0, lateral=0, v=0, t=0, **options):
    defects = [] if not kind else [dict(id=1, kind=kind, size=size, x=0, y=0)]
    return render({"res": 640, "noise": 0, **options}, defects, x, lateral, v, t, 42)


class Optics(unittest.TestCase):
    def test_click_matches_render_after_motion_and_distortion(self):
        p = dict(
            res=640,
            width=150,
            camX=8,
            camY=-9,
            tension=1.5,
            angle=25,
            distortion=0.18,
            rolling=16,
            noise=0,
        )
        state = dict(x=155, lateral=-7, v=45, t=2)
        pos = placement(p, state, [], 3, point=[0.35, 0.62])
        mark = dict(id=1, kind="hole", size=3, **pos)
        image, truth = render(p, [mark], **state, seed=42)
        x, y, w, h = truth[0]["box"]
        self.assertAlmostEqual(x + w / 2, 640 * 0.35, delta=2)
        self.assertAlmostEqual(y + h / 2, 360 * 0.62, delta=2)
        self.assertLess(image[int(360 * 0.62), int(640 * 0.35)].mean(), 50)

    def test_repeated_additions_are_separate(self):
        p = dict(res=640, width=150)
        state = dict(x=25, lateral=2, v=0, t=1)
        marks = []
        for i in range(8):
            pos = placement(p, state, marks, 4)
            marks.append(dict(id=i, kind="spot", size=4, **pos))
        image, truth = render(p, marks, **state, seed=42)
        self.assertEqual(len(truth), 8)
        n, _ = cv.connectedComponents((image[:, :, 1] < 60).astype("uint8"))
        self.assertEqual(n - 1, 8)

    def test_no_placement_on_exposed_base(self):
        state = dict(x=0, lateral=0, v=0, t=0)
        p = dict(res=320, width=100, camX=200)
        self.assertIsNone(placement(p, state, [], 4))
        self.assertIsNone(placement(p, state, [], 4, point=[0.5, 0.5]))

    def test_sensor(self):
        w, h, mm = geometry({})
        self.assertEqual((1920, 1080), (w, h))
        self.assertAlmostEqual(mm * w, 6.287 * 130 / 6)
        a, b = [frame("spot", height=z)[1][0]["diameter_px"] for z in [115, 200]]
        self.assertAlmostEqual(a / b, 200 / 115)

    def test_knit(self):
        a = frame(vignette=0)[0]
        b = frame(vignette=0, back=True)[0]
        self.assertGreater(a[:, :, 1].std(), 3)
        self.assertGreater(cv.absdiff(a, b).mean(), 2)
        self.assertGreater(a[:, :, 2].mean(), a[:, :, 0].mean())

    def test_repeatable(self):
        a = frame("paint", noise=3, t=0.03)[0]
        b = frame("paint", noise=3, t=0.03)[0]
        c = frame("paint", noise=3, t=0.07)[0]
        np.testing.assert_array_equal(a, b)
        self.assertGreater(cv.absdiff(a, c).mean(), 1)

    def test_transport_and_lens_dust(self):
        a, at = frame("spot", dust=1)
        b, bt = frame("spot", x=10, lateral=-5, dust=1)
        mm = geometry({"res": 640})[2]
        self.assertAlmostEqual((bt[0]["box"][1] - at[0]["box"][1]) * mm, 10, delta=0.3)
        self.assertAlmostEqual((bt[0]["box"][0] - at[0]["box"][0]) * mm, -5, delta=0.3)
        self.assertEqual(a[180, 240, 0], 33)
        self.assertEqual(b[180, 240, 0], 33)
        self.assertFalse(frame("spot", x=-80)[1])

    def test_subpixel(self):
        base = frame()[0]
        for d in [0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 10]:
            image, truth = frame("spot", size=d)
            px = d / geometry({"res": 640})[2]
            self.assertAlmostEqual(truth[0]["diameter_px"], px)
            area = cv.absdiff(image, base).mean(axis=2).sum() / 195
            self.assertAlmostEqual(area / (np.pi * (px / 2) ** 2), 1, delta=0.25)

    def test_hole_and_paint(self):
        def roi(kind, **p):
            return frame(kind, **p)[0][170:190, 310:330, 1]

        self.assertGreater(roi("hole", substrate=180).mean() - roi("hole").mean(), 120)
        self.assertGreater(roi("hole", backlight=1).mean() - roi("hole").mean(), 180)
        self.assertGreater(roi("paint").std(), 0.2)
        np.testing.assert_array_equal(roi("paint"), roi("paint", substrate=180))

    def test_occlusion(self):
        ds = [
            dict(id=k, kind=k, x=0, y=0, size=s)
            for k, s in [("object", 15), ("spot", 3)]
        ]
        _, truth = render({"res": 640}, ds, 0, 0, 0, 0, 42)
        self.assertEqual([d["id"] for d in truth], ["object"])

    def test_light(self):
        a = frame(light=1)[0]
        b = frame(light=0)[0]
        c = frame(shadow=1)[0]
        self.assertGreater(a.mean() - b.mean(), 100)
        self.assertGreater(a[180, 320, 0] - int(c[180, 320, 0]), 100)

    def test_motion(self):
        a = frame("spot", size=1, exposure=10, gain=0.5)[0]
        b = frame("spot", size=1, exposure=10, gain=0.5, v=300)[0]
        self.assertGreater(int(b[180, 320, 1]) - int(a[180, 320, 1]), 75)

    def test_composite(self):
        for k in ("thread", "thin", "oil", "object"):
            img, truth = frame(
                k,
                angle=13,
                distortion=0.04,
                tension=0.4,
                noise=1,
                hot=1,
                dead=1,
                jpeg=75,
                corrupt=1,
                flicker=0.2,
                hand=1,
                sharpness=0.4,
                gamma=0.8,
                contrast=0.6,
                wb=0.8,
            )
            self.assertEqual(img.shape, (360, 640, 3))
            self.assertTrue(truth)
