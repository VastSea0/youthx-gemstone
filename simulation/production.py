"""Pixel-only bridge to the unmodified Color v2 operator and guard.

BGR is converted to an RGB preview. No scene, labels, masks or defect parameters
are passed to the detector. Since inspection-photos is excluded from the handoff,
use the same explicit fabric assumption as tools/prepare.py smoke.
"""

import json
import sys
from copy import copy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from threading import Event
from time import perf_counter
from types import SimpleNamespace

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "artifacts"
MODEL = ASSETS / "color-v2"
sys.path.insert(0, str(ROOT / "youthx-gemstone/takimlar/youthx/src"))
from youthx.operator import CheckedFrame, inspection_roi
from youthx.pair import PairDetector, patch_scores
from youthx.pair_review import PairReview
from youthx.black_spots import black_spots


@lru_cache(maxsize=1)
def detector():
    sums = {
        name: digest
        for digest, name in (
            line.split(None, 1)
            for line in (ASSETS / "SHA256SUMS").read_text().splitlines()
        )
    }
    for name in ("color-v2/pair-int8.onnx", "color-v2/pair.json", "operator-roi.json"):
        data = (ASSETS / name).read_bytes()
        if name.endswith(".json"):
            data = data.replace(b"\r\n", b"\n")  # Git autocrlf
        if sha256(data).hexdigest() != sums[name]:
            raise ValueError("SHA-256 uyuşmazlığı " + name)
    roi = inspection_roi(json.loads((ASSETS / "operator-roi.json").read_text()))
    return PairDetector(MODEL, SimpleNamespace(roi=roi), Event())


class _Once:
    """Per-call proxy. Both operator modes see exactly the same ONNX output."""

    def __init__(self, net):
        self.net = net
        self.outputs = None
        self.ms = 0.0

    def run(self, names, feed):
        if self.outputs is None:
            start = perf_counter()
            self.outputs = self.net.run(names, feed)
            self.ms = 1000 * (perf_counter() - start)
        return self.outputs


def label(decision):
    if decision.error:
        return decision.error
    return (
        " + ".join(k for k, v in zip(("Delik", "Boya"), decision.flags) if v)
        or "Sağlam"
    )


def predict(im, p, stream=None, captured=0.0):
    local = copy(detector())
    start = perf_counter()
    allowed = (
        "algorithm",
        "roiX",
        "roiY",
        "roiW",
        "roiH",
        "holeThreshold",
        "paintThreshold",
    )
    opts = {k: p[k] for k in allowed if k in p}.get
    h, w = im.shape[:2]
    rgb = cv.cvtColor(
        cv.resize(im, (320, 180), interpolation=cv.INTER_AREA), cv.COLOR_BGR2RGB
    )
    local.thresholds = np.array(
        [
            opts("holeThreshold", local.thresholds[0]),
            opts("paintThreshold", local.thresholds[1]),
        ]
    )
    if not np.all((local.thresholds > 0) & (local.thresholds < 1)):
        raise ValueError("Geçersiz eşik")
    local.net = _Once(local.net)
    roi = inspection_roi(
        tuple(
            opts(key, value)
            for key, value in zip(("roiX", "roiY", "roiW", "roiH"), local.station.roi)
        )
    )
    local.station = SimpleNamespace(roi=roi)
    x, y, rw, rh = local.station.roi
    frame = CheckedFrame(1, captured, captured, "fabric", [], rgb)
    local.mode = "off"
    base = local.predict(frame)
    local.mode = "guard"
    if stream is None:
        stream = SimpleNamespace()
    profile = (roi, tuple(local.thresholds))
    if getattr(stream, "pair_profile", None) != profile:
        stream.pair_profile = profile
        stream.pair_review = PairReview()
    local.review = stream.pair_review
    guarded = local.predict(frame)
    scores, heat, spots = [], [], []
    if local.net.outputs is not None:
        logits = local.net.outputs[0]
        scores = patch_scores(logits).tolist()
        heat = logits.tolist()
        # Include candidates even when PairReview abstains before checking them.
        spots = (
            black_spots(rgb[y : y + rh, x : x + rw])
            if base.error
            else local.review.spots
        )

    def scale(l, t, r, b):
        left, top = round(int(l) * w / 320), round(int(t) * h / 180)
        return [
            left,
            top,
            round(int(r) * w / 320) - left,
            round(int(b) * h / 180) - top,
        ]

    def boxes(decision):
        return [
            scale(r.left, r.top, r.right, r.bottom)
            for r in (hit.region for hit in decision.hits)
        ]

    selected = guarded if opts("algorithm") == "Guard" else base
    reason = guarded.error if opts("algorithm") in ("Guard", "Shadow") else base.error
    return dict(
        scores=scores,
        original=label(base),
        guard=label(guarded),
        heatmap=heat,
        stop=bool(selected.hits or selected.error.startswith("DURDUR")),
        boxes=boxes(selected),
        kinds=[hit.kind for hit in selected.hits],
        originalBoxes=boxes(base),
        guardBoxes=boxes(guarded),
        spots=[scale(x + r.left, y + r.top, x + r.right, y + r.bottom) for r in spots],
        roi=scale(x, y, x + rw, y + rh),
        reason=reason or label(selected),
        ms=1000 * (perf_counter() - start),
        onnxMs=local.net.ms,
        surface="fabric-assumed",
    )
