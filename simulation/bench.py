"""Reproducible pixel-only sweeps and independent production decisions."""

from collections import Counter
import numpy as np
import csv
import json
import random
import sys
import time
from html import escape
from uuid import uuid4

import cv2 as cv
from analysis_lab import analyze
from evaluation import match, summary, overlap
from meta import RUNS, metadata
from optics import render, geometry

METHODS = ["hat", "local", "dog"]
SIZES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1, 1.5, 2, 3]
HEIGHTS = [115, 130, 150, 175, 200]


def sample(i, seed, target, calibration=False):
    # Even and odd textile tile families are reserved for separate folds.
    s = ((seed * 100003 + i) % 2147483647) * 2 + int(calibration)
    rng = random.Random(s)
    pick = rng.choice
    kind = pick(["spot", "clean", "clean", "hole", "paint", "thread", "oil"])
    if target in ("shadow", "dust"):
        kind = "clean"
    if target in ("spot", "spot-hd"):
        kind = "spot"
    h = pick(HEIGHTS)
    size = pick(SIZES if kind == "spot" else [1, 2, 4, 8])
    v = pick([1, 5, 10, 25, 50, 100, 300])
    p = dict(
        seed=s,
        res=640,
        width=150,
        height=h,
        light=pick([0.35, 0.65, 1, 1.3]),
        pitch=rng.uniform(0.53, 0.68),
        tension=rng.uniform(0.5, 1.6),
        lens=pick([5, 6, 8]),
        exposure=pick([2, 5, 8]),
        noise=rng.uniform(0.2, 2),
        focus=pick([130, h]),
        shadow=rng.random() if target == "shadow" else pick([0, 0, 0.5]),
        dust=int(target == "dust"),
        shake=rng.uniform(0, 0.3),
        speed=v / 10,
    )
    if target in ("spot", "spot-hd"):
        size, h, v = SIZES[i % 10], HEIGHTS[(i // 10) % 5], 10
        p.update(
            height=h,
            light=1,
            exposure=5,
            lens=6,
            noise=1,
            focus=h,
            shadow=0,
            tension=1,
            shake=0,
            speed=1,
            res=1920 if target == "spot-hd" else 960,
        )
    d = (
        []
        if kind == "clean"
        else [
            dict(
                id=i + 1,
                x=rng.uniform(-18, 18),
                y=rng.uniform(-40, 40),
                size=size,
                kind=kind,
                color=pick(["black", "red"]) if kind == "paint" else "black",
            )
        ]
    )
    if target == "hole-vs-paint":
        kind = "hole" if i % 2 == 0 else "paint"
        h, size, v = HEIGHTS[(i // 2) % 5], pick([2, 4, 6, 10, 15]), pick([10, 50, 200])
        p.update(
            height=h,
            light=[0.45, 0.75, 1, 1.25, 1.55][(i // 10) % 5],
            exposure=5,
            lens=6,
            focus=h,
            shadow=0,
            speed=v / 10,
            res=1920,
            substrate=pick([10, 30, 80]),
        )
        d = [
            dict(
                id=i + 1,
                kind=kind,
                size=size,
                x=rng.uniform(-10, 10),
                y=rng.uniform(-16, 8),
                color=pick(["black", "black", "blue", "red"]),
                softness=pick([0.08, 0.35]) if kind == "paint" else 0.02,
            )
        ]
    return dict(
        id=i + 1,
        seed=s,
        p=p,
        defects=d,
        v=v,
        t=0,
        kind=kind,
        size=size if d else 0,
        height=h,
        light=p["light"],
    )


def score(image, truth, p):
    a = analyze(image, p)
    result = match(truth, a["boxes"], geometry(p)[2])
    result["fp"] += a["count"] - len(a["boxes"])
    return dict(result, ms=a["ms"]), a["boxes"]


def tune(n, seed):
    presets = [
        dict(method=m, contrastLimit=c, area=a)
        for m in METHODS
        for c in [30, 45, 70]
        for a in [2, 5]
    ]
    costs = [0] * len(presets)
    for i in range(n):
        r = sample(i, seed, "mixed", True)
        im, truth = render(r["p"], r["defects"], 0, 0, r["v"], 0, r["seed"])
        for j, conf in enumerate(presets):
            q, _ = score(im, truth, {**r["p"], **conf})
            costs[j] += 5 * q["fn"] + q["fp"]
    return presets[costs.index(min(costs))]


def classify(r, im):
    from production import predict

    from surface_scan import scan

    scale = geometry(r["p"])[2]
    full, _ = scan(im, scale)
    r["surface"] = full
    r["surfaceMatch"] = match(
        r["truth"], full["spots"] if r["kind"] == "spot" else full["boxes"], scale
    )
    prod = predict(im, r["p"])
    prod.pop("heatmap", None)
    r["production"] = prod
    r["inside"] = any(overlap(t["box"], prod["roi"]) > 0 for t in r["truth"])
    label = {"hole": "Delik", "paint": "Boya", "clean": "Sağlam"}.get(r["kind"])
    issues = []
    if label:
        for name in ("original", "guard"):
            if prod[name] != label:
                issues.append(name + " → " + prod[name])
    if r["kind"] in ("spot", "clean"):
        r["spotMatch"] = match(r["truth"], prod["spots"], geometry(r["p"])[2])
        if r["spotMatch"]["fn"] or r["spotMatch"]["fp"]:
            issues.append("Nokta eşleşmedi")
    else:
        r["spotMatch"] = None
    if r["defects"] and not r["inside"]:
        issues.insert(0, "ROI dışında")
    r["failure"] = " · ".join(issues)


def surface_summary(rows):
    result = {}
    for name, kind, color in [
        ("Nokta", "spot", None),
        ("Delik", "hole", None),
        ("Boya", "paint", None),
        ("Siyah boya", "paint", "black"),
        ("Temiz", "clean", None),
    ]:
        group = [
            r
            for r in rows
            if r["kind"] == kind and (not color or r["defects"][0]["color"] == color)
        ]
        if not group:
            continue

        def correct(r, key):
            if kind == "spot":
                return r["surfaceMatch" if key == "surface" else "spotMatch"]["tp"]
            if key == "surface":
                if kind == "clean":
                    return bool(r["surface"]["fraction"] and not r["surface"]["boxes"])
                return match(
                    r["truth"],
                    r["surface"]["boxes"],
                    geometry(r["p"])[2],
                    classes=r["surface"]["kinds"],
                )["tp"]
            return (
                r["production"][key]
                == {"hole": "Delik", "paint": "Boya", "clean": "Sağlam"}[kind]
            )

        line = dict(n=len(group))
        for key in ("original", "guard", "surface"):
            line[key] = sum(correct(r, key) for r in group)
        line["extraBoxes"] = sum(r["surfaceMatch"]["fp"] for r in group)
        line["decisions"] = dict(Counter(r["surface"]["label"] for r in group))
        if kind == "paint":
            line["asHole"] = {
                k: sum(
                    "hole" in r["surface"]["kinds"]
                    if k == "surface"
                    else r["production"][k] == "Delik"
                    for r in group
                )
                for k in ("original", "guard", "surface")
            }
        if kind == "clean":
            line["noMask"] = sum(not r["surface"]["fraction"] for r in group)
            line["falseFrames"] = sum(bool(r["surface"]["boxes"]) for r in group)
        if kind == "spot":
            line["bySize"] = {
                str(size): [
                    sum(correct(r, k) for r in group if r["size"] == size)
                    for k in ("original", "surface")
                ]
                for size in sorted({r["size"] for r in group})
            }
        result[name] = line
    return result


def production_summary(rows):
    timings = [r["production"]["onnxMs"] for r in rows if r["production"]["onnxMs"] > 0]
    spots = [
        dict(r["spotMatch"], kind=r["kind"], ms=r["production"]["ms"])
        for r in rows
        if r["spotMatch"]
    ]
    result = dict(
        spots=summary(spots) if spots else None,
        onnxCalls=len(timings),
        onnxP50P95ms=np.percentile(timings, [50, 95]).tolist() if timings else None,
        p50_p95_ms=np.percentile(
            [r["production"]["ms"] for r in rows], [50, 95]
        ).tolist(),
    )
    for key in ("original", "guard"):
        result[key] = {
            k: dict(Counter(r["production"][key] for r in rows if r["kind"] == k))
            for k in ("hole", "paint", "clean")
        }
    return result


def reports(folder, data, pictures):
    rows = data["rows"]
    with (folder / "report.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False)
                    if isinstance(v, (list, dict))
                    else v
                    for k, v in r.items()
                }
            )

    def block(item):
        return (
            "<pre>" + escape(json.dumps(item, indent=2, ensure_ascii=False)) + "</pre>"
        )

    body = [
        """<!doctype html><html lang="tr"><meta charset="utf-8">
    <title>YouthX • Deney raporu</title><style>
    body{font:14px Segoe UI,sans-serif;color:#203045;max-width:840px;margin:auto}
    h1,h2{border-bottom:1px solid #ddd;padding-bottom:6px}
    section,figure{break-inside:avoid}meter{width:50%}b{display:inline-block;width:100px}
    img{width:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px}
    </style><h1>YouthX • Sentetik deney</h1>
    <p>Fizik ve optik tahminidir. Her sahne tek kare. Üretim sınıfları kare düzeyinde,
    siyah noktalar ve deneysel adaylar kutu eşleştirmesiyle sayıldı.</p>"""
    ]
    body.append(
        "<h2>Color v2 · ONNX ve üretim kararları</h2>" + block(data["production"])
    )
    labels = {"paint": "Boya", "hole": "Delik"}
    for key, label in [
        ("height", "Kamera yüksekliği (mm)"),
        ("light", "Bağıl ışık"),
        ("v", "Hız (mm/sn)"),
    ]:
        defects = [r for r in rows if r["kind"] in labels]
        if not defects:
            continue
        body.append(f"<section><h2>{label} · tek doğru sınıf oranı</h2>")
        for val in sorted({r[key] for r in defects}):
            group = [r for r in defects if r[key] == val]
            for mode in ["original", "guard"]:
                hits = sum(r["production"][mode] == labels[r["kind"]] for r in group)
                body.append(
                    f'<p><b>{val} · {mode}</b><meter value="{hits / len(group)}"></meter> {hits}/{len(group)}</p>'
                )
        body.append("</section>")
    dots = [r for r in rows if r["kind"] == "spot" and r["inside"]]
    if dots:
        body.append("<section><h2>ROI ile kesişen siyah noktalar · üretim adayı</h2>")
        for size in sorted({r["size"] for r in dots}):
            group = [r for r in dots if r["size"] == size]
            hits = sum(r["spotMatch"]["tp"] for r in group)
            body.append(
                f'<p><b>{size} mm</b><meter value="{hits / len(group)}"></meter> {hits}/{len(group)}</p>'
            )
        body.append("</section>")
    body.append("<h2>Tam yüzey · eşleşen kareler</h2>")
    for name, line in data["surface"].items():
        body.append(
            f"""<p>{name} ({line["n"]} kare) · Original {line["original"]} · Guard {line["guard"]} · Tam yüzey {line["surface"]} · Ek kutu {line["extraBoxes"]}</p>"""
        )
        body.append(block(line))
    body.append("<h2>Deneysel Black hat · kutu sonuçları</h2>")
    body.append(
        block(
            {
                k: data[k]
                for k in [
                    "target",
                    "seed",
                    "n",
                    "seconds",
                    "summary",
                    "systemRecall",
                    "suggested",
                ]
            }
        )
    )
    body.append("<h2>Deneysel yöntemler</h2>")
    for m, q in data["comparison"].items():
        body.append(
            f"<p>{m} · Duyarlılık {q['recall']} · Kesinlik {q['precision']} · Yanlış aday {q['fp']}</p>"
        )
    for key, title in [
        ("size", "Çap (mm)"),
        ("kind", "Tür"),
        ("height", "Yükseklik (mm)"),
        ("light", "Bağıl ışık"),
        ("v", "Hız (mm/s)"),
    ]:
        body.append(f"<section><h2>{title} · Duyarlılık ve yanlış aday sayısı</h2>")
        for val in sorted(set(r[key] for r in rows)):
            group = [r for r in rows if r[key] == val]
            q = summary(group)
            body.append(
                f'<p><b>{val}</b><meter value="{q["recall"] or 0}"></meter> '
                f"{q['recall'] if q['recall'] is not None else '—'} · {q['fp']} yanlış · n={len(group)}</p>"
            )
        body.append("</section>")
    for name in pictures:
        body.append(
            f'<figure>Hatalı sahne {name} · yeşil gerçek kutu, kırmızı aday<img src="{name}"></figure>'
        )
    body.append(block(data["meta"]))
    page = folder / "report.html"
    page.write_text("".join(body) + "</html>", encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            tab = browser.new_page()
            tab.goto(page.as_uri())
            tab.pdf(
                path=str(folder / "report.pdf"),
                format="A4",
                print_background=True,
                margin=dict.fromkeys(["left", "top", "right", "bottom"], "15mm"),
            )
            browser.close()
    except Exception as e:
        data["pdfError"] = str(e)
    (folder / "report.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8"
    )


def run(n, seed, target="mixed"):
    if (
        target
        not in (
            "mixed",
            "spot",
            "spot-hd",
            "shadow",
            "dust",
            "optimize",
            "hole-vs-paint",
        )
        or not 1 <= n <= 10000
    ):
        raise ValueError("Hedef veya senaryo sayısı geçersiz (1–10000).")
    start = time.perf_counter()
    folder = RUNS / uuid4().hex
    folder.mkdir()
    suggested = tune(min(n, 100), seed) if target == "optimize" else None
    scores = {m: [] for m in METHODS}
    if suggested:
        scores["öneri"] = []
    rows, pictures = [], []
    for i in range(n):
        r = sample(i, seed, target)
        im, truth = render(r["p"], r["defects"], 0, 0, r["v"], 0, r["seed"])
        for m in scores:
            conf = suggested if m == "öneri" else {"method": m}
            q, boxes = score(im, truth, {**r["p"], **conf})
            scores[m].append(dict(q, kind=r["kind"]))
            if m == "hat":
                r.update(q, truth=truth, boxes=boxes[:50])
        r["missing"] = len(r["defects"]) - len(truth)
        classify(r, im)
        rows.append(r)
        if (r["failure"] or (target == "optimize" and (r["fp"] or r["fn"]))) and len(
            pictures
        ) < 6:
            name = str(i + 1) + ".png"
            cv.imencode(".png", im)[1].tofile(folder / ("raw-" + name))
            for b in (
                r["production"]["spots"]
                if target in ("spot", "spot-hd")
                else r["production"]["boxes"]
            ):
                cv.rectangle(im, b, (50, 20, 255), 2)
            for d in truth:
                cv.rectangle(im, d["box"], (60, 200, 20), 1)
            cv.imencode(".png", im)[1].tofile(folder / name)
            pictures.append(name)
        if __name__ == "__main__" and i == 4 and n >= 1000:
            print(
                "Tahmini kalan saniye",
                round((time.perf_counter() - start) * (n - 5) / 5),
                flush=True,
            )
    q = summary(rows)
    total = sum(len(r["defects"]) for r in rows)
    data = dict(
        id=folder.name,
        meta=metadata(),
        n=n,
        seed=seed,
        target=target,
        summary=q,
        rows=rows,
        systemRecall=q["tp"] / total if total else None,
        suggested=suggested,
        comparison={k: summary(v) for k, v in scores.items()},
        seconds=time.perf_counter() - start,
    )
    data["production"] = production_summary(rows)
    data["surface"] = surface_summary(rows)
    data["surfaceMsP50P95"] = np.percentile(
        [r["surface"]["ms"] for r in rows], [50, 95]
    ).tolist()
    data["meta"]["model"] = "Color v2 • pair-int8.onnx • CPU"
    reports(folder, data, pictures)
    return data


if __name__ == "__main__":
    report = run(
        int(sys.argv[1]),
        int(sys.argv[2]),
        sys.argv[3] if len(sys.argv) > 3 else "mixed",
    )
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("rows", "meta")}, indent=2
        )
    )
