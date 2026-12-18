"""Reproducible paired stress tests. Only the evaluator reads geometric truth."""

import argparse
import hashlib
import json
import random
import time
from collections import Counter
from pathlib import Path
import cv2 as cv
import numpy as np
from evaluation import match
from optics import _surface, geometry, render
from surface_scan import scan
from panel import confirm, suitable
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
STORE = ROOT / "runs" / "auto"
KINDS = ("clean", "hole", "paint", "spot")
GROUPS = 32


def scenarios(seed, i):
    key = seed * 1000 + i
    rng = random.Random(key)
    pick = rng.choice
    h = pick([150, 165, 175])
    p = dict(
        res=1920,
        height=h,
        focus=h,
        width=pick([110, 130, 145]),
        substrate=pick([15, 30, 55]),
        light=pick([0.65, 0.9, 1.05, 1.3]),
        shadow=pick([0, 0.3, 0.6]),
        wb=[0.88, 0.94, 1, 1.10][i % 4],
        noise=pick([0.7, 1.6]),
        angle=pick([-4, 0, 4]),
        jpeg=[100, 95, 85, 100][(i // 4) % 4],
    )
    v = pick([10, 40, 80])
    size = pick([2, 4, 6, 9])
    y = pick([-1, 1]) * (
        p["width"] / 2 - size / 2 - 2 if i % 3 == 0 else rng.uniform(0, 39)
    )
    x = rng.uniform(-20, 20)
    spot = pick([0.2, 0.3, 0.5, 0.75, 1])
    for kind in KINDS:
        marks = (
            []
            if kind == "clean"
            else [
                dict(
                    id=1,
                    kind=kind,
                    size=spot if kind == "spot" else size,
                    x=x,
                    y=y,
                    color="black",
                )
            ]
        )
        yield dict(p=p, defects=marks, seed=key, v=v, kind=kind)


def stress_scenarios(seed, i):
    """Expand the optical envelope without changing the regular benchmark."""
    rng = random.Random(seed * 1000 + i + 8450123)
    speed = rng.choice([20, 60, 100, 140, 180])
    offset = rng.choice([-8, -4, 0, 0, 5, 10])
    softness = rng.choice([0.08, 0.15, 0.25, 0.4])
    config = dict(
        angle=rng.uniform(-9, 9),
        substrate=rng.choice([10, 18, 40, 65, 80]),
        noise=rng.uniform(0.7, 2.5),
        jpeg=rng.choice([80, 90, 95, 100]),
        gamma=rng.choice([0.9, 1, 1.1]),
        dead=bool(i % 5 == 0),
    )
    for case in scenarios(seed, i):
        p = case["p"]
        case["p"] = dict(p, **config, focus=p["height"] + offset)
        case["v"] = speed
        if case["kind"] == "paint":
            case["defects"][0]["softness"] = softness
        yield case


def evaluate(case):
    p = case["p"]
    im, truth = render(p, case["defects"], 0, 0, case["v"], 0, case["seed"])
    mm = geometry(p)[2]
    r, m = scan(im, mm)
    single = r["label"]
    if case.get("panel") and any(suitable(d) for d in r["items"]):
        on, _ = render(
            dict(p, backlight=0.85),
            case["defects"],
            0,
            0,
            case["v"],
            0,
            case["seed"],
            sensor_seed=case["seed"] + 1000003,
        )
        confirm(im, on, r, m)
    kind = case["kind"]
    if len(truth) != len(case["defects"]):
        raise ValueError("Invisible test mark")
    q = match(truth, r["boxes"], mm)
    if kind == "clean":
        ok = bool(r["fraction"] and not r["boxes"])
    elif kind == "spot":
        ok = bool(match(truth, r["spots"], mm)["tp"])
    else:
        ok = bool(match(truth, r["boxes"], mm, classes=r["kinds"])["tp"])
    ref = np.abs(next(_surface(p, 0, 0, case["v"], 0))) <= p["width"] / 2
    return dict(
        case,
        single=single,
        correct=ok,
        fp=q["fp"],
        miss=q["fn"],
        items=r["items"],
        label=r["label"],
        leak=int(np.count_nonzero((m > 0) & ~ref)),
        pixels=int(ref.sum()),
        lost=int(np.count_nonzero(ref & (m == 0))),
        ms=r["ms"],
    )


def summarize(rows):
    counts = {
        k: [
            sum(x["correct"] for x in rows if x["kind"] == k),
            sum(x["kind"] == k for x in rows),
        ]
        for k in KINDS
    }
    errors = Counter((r["kind"] + " → " + r["label"]) for r in rows if not r["correct"])
    return dict(
        correct=counts,
        errors=dict(errors.most_common()),
        extra=sum(x["fp"] for x in rows),
        leakedPixels=sum(x["leak"] for x in rows),
        coverage=round(
            1 - sum(x["lost"] for x in rows) / sum(x["pixels"] for x in rows), 6
        ),
        p95=round(float(np.percentile([x["ms"] for x in rows], 95)), 2),
    )


def save(path, contents):
    tmp = path.with_suffix("." + uuid4().hex + ".tmp")
    try:
        tmp.write_text(contents, encoding="utf8")
        for attempt in range(7):
            try:
                tmp.replace(path)
                return
            except PermissionError:
                if attempt == 6:
                    raise
                time.sleep(0.05 * 2**attempt)
    finally:
        tmp.unlink(missing_ok=True)


def scan_version():
    return hashlib.sha256(
        b"".join(
            (ROOT / name).read_bytes()
            for name in [
                "auto_scan.py",
                "panel.py",
                "surface_scan.py",
                "optics.py",
                "evaluation.py",
            ]
        )
    ).hexdigest()[:12]


def run(seed=None, groups=GROUPS, store=STORE, *, panel=False, stress=False):
    store.mkdir(exist_ok=True, parents=True)
    digest = scan_version()
    if stress:
        digest = "stress" + digest
    if panel:
        digest = "panel" + digest
    if seed is None:
        partial = sorted(
            p
            for p in store.glob(f"*-{groups}-{digest}")
            if not (p / "complete.json").exists()
        )
        seed = int(partial[0].name.split("-")[0]) if partial else int(time.time())
    folder = store / f"{seed}-{groups}-{digest}"
    folder.mkdir(exist_ok=True)
    print(folder, flush=True)
    generator = stress_scenarios if stress else scenarios
    rows = []
    for i in range(groups):
        file = folder / f"{i:03}.json"
        if not file.exists():
            batch = [evaluate(dict(c, panel=panel)) for c in generator(seed, i)]
            save(file, json.dumps(batch, ensure_ascii=False, indent=2))
        rows.extend(json.loads(file.read_text(encoding="utf8")))
        stats = summarize(rows)
        save(
            folder / "README.md",
            f"# Tarama {seed} · {i + 1}/{groups} grup\n\nKod özeti {digest}. Sürdürmek için simulation klasöründe `.venv\\Scripts\\python.exe auto_scan.py --seed {seed} --groups {groups}{' --panel' if panel else ''}{' --stress' if stress else ''}` çalıştırın.\n\n```json\n"
            + json.dumps(stats, ensure_ascii=False, indent=2)
            + "\n```\n",
        )
    save(folder / "complete.json", json.dumps(stats, ensure_ascii=False, indent=2))
    print(stats)
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int)
    parser.add_argument(
        "--groups", type=int, choices=range(1, 501), metavar="1..500", default=GROUPS
    )
    parser.add_argument("--panel", action="store_true")
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    cv.setNumThreads(4)
    run(args.seed, args.groups, panel=args.panel, stress=args.stress)
