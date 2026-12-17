"""Boundary cases for the single-exposure decision, independent of panel mode."""

from collections import Counter
from auto_scan import scenarios, evaluate
import cv2 as cv


def cases(seed, mode, n):
    for i in range(n):
        for case in list(scenarios(seed, i))[1:3]:
            d = case["defects"][0]
            d["size"] = 2
            if mode in ("sharp", "combined") and d["kind"] == "paint":
                d["softness"] = 0.08
            if mode == "fast":
                case["v"] = 180
            if mode == "combined":
                case["v"] = 180 if i % 2 else 100
            yield case


if __name__ == "__main__":
    cv.setNumThreads(3)
    for mode, seed, n in (
        ("sharp", 7254, 24),
        ("fast", 7254, 24),
        ("combined", 42751, 32),
    ):
        counts = Counter()
        for c in cases(seed, mode, n):
            r = evaluate(c)
            counts[(r["kind"], r["label"])] += 1
            if not r["correct"]:
                print(mode, r["seed"], r["kind"], r["label"], flush=True)
        print(mode, counts, flush=True)
