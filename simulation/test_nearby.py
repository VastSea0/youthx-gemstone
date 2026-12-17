"""Matched pairs of isolated and closely spaced defects."""

import argparse
import random
import unittest
from collections import Counter
import cv2 as cv
from evaluation import match
from surface_scan import scan
from optics import render, geometry
from panel import confirm


def trial(i, seed=130000, dots=True):
    rng = random.Random(i + seed)
    h = rng.choice((150, 165, 175))
    p = dict(
        height=h,
        focus=h,
        res=1920,
        width=145,
        light=rng.choice([0.65, 1, 1.25]),
        substrate=rng.choice([15, 30, 55]),
        angle=rng.randrange(-5, 6),
        jpeg=rng.choice([85, 95, 100]),
        wb=rng.choice([0.88, 1, 1.1]),
        noise=rng.choice([1, 1.6]),
    )
    gap = (0.25, 0.5, 1, 2)[i % 4]
    marks = []
    for j, kind in enumerate(("paint", "hole")):
        x = (-1 if j else 1) * 14
        marks.append(
            dict(id=j + 1, kind=kind, x=x, y=0, size=6, roughness=0, color="black")
        )
        if dots:
            marks.append(dict(id=j + 3, kind="spot", x=x, y=3 + 0.2 + gap, size=0.4))
    seed = seed + 4000 + i
    mm = geometry(p)[2]
    im, t = render(p, marks, 0, 0, 20, 0, seed)
    s, m = scan(im, mm)
    on, _ = render(
        dict(p, backlight=0.85), marks, 0, 0, 20, 0, seed, sensor_seed=seed + 12345
    )
    confirm(im, on, s, m)
    hits = []
    q = match(t, s["boxes"], mm, classes=s["kinds"], identified=hits)
    return sorted(hits), q["fp"], s


class NearbyTests(unittest.TestCase):
    def test_visible_dots_by_large_marks(self):
        for i in (0, 5):
            with self.subTest(i=i):
                hits, extra, _ = trial(i)
                self.assertEqual(hits, [1, 2, 3, 4])
                self.assertEqual(extra, 0)

    def test_no_split_when_isolated(self):
        hits, extra, _ = trial(0, dots=False)
        self.assertEqual(hits, [1, 2])
        self.assertEqual(extra, 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=130000)
    args = parser.parse_args()
    cv.setNumThreads(3)
    for dots in (True, False):
        stats = Counter()
        for i in range(40):
            hits, extra, _ = trial(i, seed=args.seed, dots=dots)
            stats["large"] += sum(j <= 2 for j in hits)
            stats["dots"] += sum(j > 2 for j in hits)
            stats["extra"] += extra
            if len(hits) != (4 if dots else 2) or extra:
                print("case", i, hits, extra)
        print("with dots" if dots else "isolated", dict(stats), flush=True)
