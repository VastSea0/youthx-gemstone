from math import hypot
import numpy as np


def overlap(a, b):
    x, y, w, h = a
    u, v, s, t = b
    inter = max(0, min(x + w, u + s) - max(x, u)) * max(
        0, min(y + h, v + t) - max(y, v)
    )
    return inter / max(1e-9, w * h + s * t - inter)


def match(truth, boxes, scale, *, classes=None, identified=None):
    pairs = []
    for i, item in enumerate(truth):
        x, y, w, h = item["box"]
        for j, (u, v, s, t) in enumerate(boxes):
            if classes is not None and classes[j] != item["kind"]:
                continue
            score = overlap(item["box"], boxes[j])
            dist = hypot(x + w / 2 - u - s / 2, y + h / 2 - v - t / 2)
            if score >= 0.25 or (max(w, h, s, t) * scale <= 2 and dist * scale <= 0.4):
                pairs.append((score, -dist, i, j))
    seen = set()
    used = set()
    scores = []
    for score, _, i, j in sorted(pairs, reverse=True):
        if i not in seen and j not in used:
            seen.add(i)
            used.add(j)
            scores.append(score)
            if identified is not None:
                identified.append(truth[i]["id"])
    return dict(
        tp=len(seen),
        fp=len(boxes) - len(used),
        fn=len(truth) - len(seen),
        tn=int(not boxes and not truth),
        iou=float(np.mean(scores)) if scores else None,
    )


def summary(rows):
    def ratio(a, b):
        return round(a / b, 4) if b else None

    tp, fp, fn, tn = [sum(r[k] for r in rows) for k in ["tp", "fp", "fn", "tn"]]
    negatives = [r for r in rows if r["kind"] == "clean"]
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
        specificity=ratio(tn, len(negatives)),
        p50_p95_p99_ms=np.percentile([r["ms"] for r in rows], [50, 95, 99]).tolist(),
    )


class Track:
    """Physical ID accounting downstream of predictions, including recrossings."""

    def __init__(self):
        self.items = {}
        self.frames = 0
        self.fp = 0
        self.previous = None

    def observe(self, defects, t, visible):
        for d in defects:
            self.items.setdefault(
                d["id"],
                dict(
                    kind=d["kind"],
                    entry=None,
                    exit=None,
                    inView=False,
                    roiSeconds=0,
                    analyses=0,
                    hits=0,
                    first=None,
                    lastSeen=None,
                ),
            )
        ids = {v["id"] for v in visible}
        for key, item in self.items.items():
            if key in ids:
                if item["entry"] is None:
                    item["entry"] = t
                item.update(inView=True, exit=None, lastSeen=t)
            elif item["inView"]:
                item.update(inView=False, exit=t)

    def evaluate(self, t, truth, model, scale):
        if t == self.previous:
            return
        self.frames += 1
        dt = 0 if self.previous is None else max(0, t - self.previous)
        self.previous = t
        ids = []
        q = match(truth, model["boxes"], scale, classes=model["kinds"], identified=ids)
        self.fp += q["fp"]
        for key, item in self.items.items():
            inside = any(
                v["id"] == key and overlap(v["box"], model["roi"]) > 0 for v in truth
            )
            if inside:
                item["analyses"] += 1
                if item.get("prevROI"):
                    item["roiSeconds"] += dt
            item["prevROI"] = inside
            if key in ids:
                item["hits"] += 1
                if item["first"] is None:
                    item["first"] = t

    def snapshot(self):
        supported = [v for v in self.items.values() if v["kind"] in ("hole", "paint")]
        return dict(
            physical=len(supported),
            observed=sum(bool(v["analyses"]) for v in supported),
            detected=sum(bool(v["hits"]) for v in supported),
            frames=self.frames,
            falseBoxes=self.fp,
            items=self.items,
        )
