"""Optional registered off/on backlight experiment for synthetic frames."""

from time import perf_counter
import cv2 as cv
import numpy as np
from surface_scan import LABELS


def suitable(item):
    x, y, w, h = item["box"]
    return (
        item["kind"] in ("hole", "paint", "unknown")
        and min(w, h) >= 8
        and min(w, h) >= 0.5 * max(w, h)
        and item["mm"] >= 1.35
    )


def confirm(off, on, result, mask):
    """Use only registered pixels. No labels, motion state or material coordinates."""
    start = perf_counter()
    if off.shape != on.shape or mask.shape != off.shape[:2]:
        raise ValueError("Panel görüntüleri hizalı olmalı")
    delta = cv.subtract(
        cv.cvtColor(on, cv.COLOR_BGR2GRAY),
        cv.cvtColor(off, cv.COLOR_BGR2GRAY),
        dtype=cv.CV_16S,
    )
    sampled = delta[::8, ::8]
    interior = mask[::8, ::8] > 0
    exterior = cv.dilate(mask[::8, ::8], np.ones((3, 3), np.uint8)) == 0
    cloth = float(np.median(sampled[interior])) if interior.any() else 0
    # A visible brightened plate or a measurable change of diffuse fabric
    # illumination is needed before interpreting a lack of transmission.
    panel = exterior.sum() > 60 and np.median(sampled[exterior]) > 80
    valid = bool((panel or cloth >= 5) and -3 <= cloth <= 45)
    result["panel"] = "Çift ışık" if valid else "Panel yanıtı yetersiz"
    if not valid:
        return
    for item in result["items"]:
        if not suitable(item):
            continue
        x, y, w, h = item["box"]
        core = delta[y + h // 3 : y + h - h // 3, x + w // 3 : x + w - w // 3]
        gain = float(np.median(core)) - cloth
        item["singleKind"] = item["kind"]
        item["gain"] = round(gain, 1)
        if gain > 70 and np.mean(core > cloth + 55) > 0.75:
            item.update(kind="hole", reason="Alt ışık merkezden geçiyor")
        elif gain < 20 and np.mean(core < cloth + 35) > 0.85:
            if item["kind"] == "hole":
                item.update(kind="unknown", reason="Delik doğrulanmadı, ışık geçmiyor")
            elif item["kind"] == "unknown" and item["reason"] in (
                "Renk ayrımı zayıf",
                "Zemin ve kumaş tonları ayrışmıyor",
                "Kumaş rengi ölçülemedi",
            ):
                item.update(kind="paint", reason="Işık geçirmeyen leke adayı")
        else:
            item.update(kind="unknown", reason="Kısmi ışık geçişi")
    result["kinds"] = [d["kind"] for d in result["items"]]
    if result["kinds"]:
        result["label"] = " + ".join(dict.fromkeys(LABELS[k] for k in result["kinds"]))
    result["ms"] += (perf_counter() - start) * 1000
