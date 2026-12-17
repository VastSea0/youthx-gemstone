"""Pixel-only experimental analysis. No access to scene metadata."""

import time
import cv2 as cv
import numpy as np


def inspect(image, *, contrast=45, area=3, radius=12, roi=95, method="hat"):
    start = time.perf_counter()
    gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
    h, w = gray.shape
    x = round(w * (100 - roi) / 200)
    y = round(h * (100 - roi) / 200)
    g = gray[y : h - y, x : w - x]
    k = int(radius) * 2 + 1
    if method == "dog":
        signal = cv.subtract(
            cv.GaussianBlur(g, (k, k), 0), cv.GaussianBlur(g, (3, 3), 0)
        )
    elif method == "local":
        signal = cv.subtract(cv.blur(g, (k, k)), g)
    else:
        signal = cv.morphologyEx(g, cv.MORPH_BLACKHAT, np.ones((k, k), np.uint8))
    mask = cv.threshold(signal, contrast, 255, cv.THRESH_BINARY)[1]
    stats = cv.connectedComponentsWithStats(mask)[2][1:]
    boxes = []
    for a, b, c, d, n in stats[stats[:, 4] >= area]:
        if c * d < g.size * 0.3:
            boxes.append([int(a + x), int(b + y), int(c), int(d)])
    hist = cv.calcHist([g], [0], None, [32], [0, 256]).flatten()
    return dict(
        boxes=boxes[:500],
        count=len(boxes),
        roi=[x, y, w - 2 * x, h - 2 * y],
        mean=float(g.mean()),
        std=float(g.std()),
        focus=float(cv.Laplacian(g, cv.CV_32F).var()),
        hist=(hist / g.size).tolist(),
        bgr=cv.mean(image)[:3],
        ms=1000 * (time.perf_counter() - start),
    )


def analyze(im, p):
    return inspect(
        im,
        **{
            k: p[k]
            for k in ["contrastLimit", "area", "radius", "roi", "method"]
            if k in p and k != "contrastLimit"
        },
        contrast=p.get("contrastLimit", 45),
    )
