"""Full-frame jersey inspection. Inputs are pixels and camera scale only."""

from time import perf_counter
import cv2 as cv
import numpy as np

LABELS = {
    "spot": "Nokta adayı",
    "hole": "Delik",
    "paint": "Boya",
    "unknown": "Belirsiz iz",
}


def fabric_mask(gray):
    """Estimate the outer textile boundary, preserving dark internal openings."""
    h, w = gray.shape
    bright = float(np.percentile(gray[::6, ::6], 90))
    mask = np.zeros_like(gray)
    if bright < 48:
        return mask
    smooth = cv.GaussianBlur(gray, (5, 5), 0)
    light = cv.threshold(smooth, max(38, bright * 0.49), 255, cv.THRESH_BINARY)[1]
    contours, _ = cv.findContours(light, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if cv.contourArea(c) >= 0.045 * w * h:
            cv.drawContours(mask, [c], 0, 255, -1)
    return mask


def plate_reference(im, fabric):
    """Estimate the colour cast from the dark support outside the fabric."""
    sample = im[::6, ::6]
    mask = fabric[::6, ::6]
    outside = cv.dilate(mask, np.ones((5, 5), np.uint8)) == 0
    if outside.sum() < 100:
        return None
    plate = sample[outside]
    plate = plate[(plate.min(axis=1) > 4) & (plate.max(axis=1) < 125)]
    if len(plate) < 100:
        return None
    # Normalise exposure. Reject bright, tinted or inconsistent backgrounds.
    b, g, r = plate.mean(axis=0)
    if max(b, g, r) > 1.45 * min(b, g, r):
        return None
    delta = (plate[:, 2].astype(float) - plate[:, 0]) / plate.mean(axis=1)
    if delta.std() > 0.085:
        return None
    return (r - b) / np.mean([b, g, r])


def describe(im, region, box, mm, chromatic, reference):
    x, y, w, h = box
    if min(w, h) < 4 or max(w, h) * mm < 1.35:
        return "spot", "Küçük koyu bölge"
    patch = im[y : y + h, x : x + w]
    dist = cv.distanceTransform(np.pad(region, 1), cv.DIST_L2, 5)[1:-1, 1:-1]
    core = patch[(dist > max(1, dist.max() * 0.45)) & (region > 0)]
    if len(core) < 6:
        return "unknown", "Çekirdek çok küçük"
    b, g, r = core.mean(axis=0)
    color = max(b, g, r) - min(b, g, r)
    if color > max(13, 0.32 * max(b, g, r)):
        return "paint", "Belirgin renk farkı"
    # A pale substrate, shading or sensor clipping can make a single view ambiguous.
    if min(w, h) / max(w, h) < 0.35:
        return "unknown", "Uzun veya ince iz"
    value = float(np.mean([b, g, r]))
    if value < 4:
        return "unknown", "Koyu bölgede ayrıntı yetersiz"
    if reference is not None and abs(reference) > 0.04:
        # Relative chroma is more stable than absolute neutrality under
        # changes of white balance. Avoid extrapolating from weak signals.
        residual = (r - b) - reference * value
        if residual >= max(0.85, 0.09 * value):
            return "paint", "Zemine göre kumaş tonu korunuyor"
        # Compression can quantise the pigment and plate to the same
        # chroma. Require closer agreement toward the warm fabric tone.
        if -max(0.45, 0.055 * value) <= residual <= max(0.35, 0.03 * value):
            return "hole", "Açıklığın tonu zeminle uyumlu"
        return "unknown", "Zemin ve kumaş tonları ayrışmıyor"
    if color >= max(0.85, 0.065 * value) and r > b:
        return "paint", "Koyu bölgede kumaş tonu korunuyor"
    if not chromatic:
        # When highlights clip, the transition at an opening may still
        # contain unsaturated fabric pixels. Require a local reference.
        rim = im[max(0, y - 2) : y + h + 2, max(0, x - 2) : x + w + 2]
        mid = rim[(rim[:, :, 2] < 245) & (rim[:, :, 0] > 85)]
        if len(mid) < 16:
            return "unknown", "Kumaş rengi ölçülemedi"
        blue, _, red = mid.mean(axis=0)
        if red - blue <= 0.055 * red:
            return "unknown", "Kumaş rengi ölçülemedi"
    if color <= max(0.38, 0.035 * value):
        return "hole", "Nötr, koyu açıklık adayı"
    return "unknown", "Renk ayrımı zayıf"


def scan(im, mm):
    start = perf_counter()
    gray = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    h, w = gray.shape
    fabric = fabric_mask(gray)
    # A box is accepted only if its full one-pixel neighbourhood is
    # textile. Use this effective mask for display and coverage too.
    interior = cv.erode(fabric, np.ones((3, 3), np.uint8))
    area = cv.countNonZero(interior)
    mean = cv.mean(im[::8, ::8], mask=fabric[::8, ::8])[:3]
    # Check for a warm fabric reference even if highlights clip.
    chromatic = mean[2] - mean[0] > 0.055 * max(mean)
    if not chromatic and max(mean) > 225:
        sample = im[::8, ::8]
        mid = (fabric[::8, ::8] > 0) & (sample[:, :, 2] < 252) & (sample[:, :, 0] > 100)
        if mid.sum() > 50:
            b, g, r = sample[mid].mean(axis=0)
            chromatic = r - b > 0.055 * r
    found = []
    if area:
        # Estimate local illumination from a coarse upper envelope. Avoid
        # introducing a light/dark edge at the boundary of the black plate.
        small = cv.resize(
            gray, (max(1, w // 6), max(1, h // 6)), interpolation=cv.INTER_AREA
        )
        radius = max(2, min(60, round(9 / mm / 6)))
        kernel = np.ones((2 * radius + 1,) * 2, np.uint8)
        base = cv.resize(cv.morphologyEx(small, cv.MORPH_CLOSE, kernel), (w, h))
        signal = cv.subtract(base, gray)
        dark = cv.bitwise_and(
            cv.compare(signal, cv.convertScaleAbs(base, alpha=0.43), cv.CMP_GT),
            cv.threshold(signal, 32, 255, cv.THRESH_BINARY)[1],
            mask=fabric,
        )
        candidates, _ = cv.findContours(dark, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
        reference = plate_reference(im, fabric) if candidates else None
        # Soft pigment edges may split into tiny islands. Suppress weak
        # fragments near a large component, retaining isolated dark dots.
        large = [c for c in candidates if cv.contourArea(c) * mm * mm > 5]
        halo = None
        if large:
            halo = np.zeros_like(gray)
            cv.drawContours(halo, large, -1, 255, -1)
            radius = min(32, max(2, round(1.1 / mm)))
            halo = cv.dilate(halo, np.ones((2 * radius + 1,) * 2, np.uint8))
        for c in candidates:
            x, y, a, b = box = cv.boundingRect(c)
            if max(a, b) > 7 * max(1, min(a, b)) or a * b > 0.15 * area:
                continue
            if a * b == 1:
                continue
            local = np.zeros((b, a), np.uint8)
            cv.drawContours(local, [c], 0, 255, -1, offset=(-x, -y))
            n = cv.countNonZero(local)
            if n < 2 or n < 0.24 * a * b:
                continue
            roi = interior[y : y + b, x : x + a]
            if cv.countNonZero(roi) != roi.size:
                continue
            if (
                min(a, b) < 3
                and cv.mean(signal[y : y + b, x : x + a], mask=local)[0] < 60
            ):
                continue
            if (
                halo is not None
                and max(a, b) * mm < 1.2
                and halo[y + b // 2, x + a // 2]
            ):
                if (
                    cv.mean(gray[y : y + b, x : x + a], mask=local)[0]
                    > 0.28 * cv.mean(base[y : y + b, x : x + a], mask=local)[0]
                ):
                    continue
            kind, reason = describe(im, local, box, mm, chromatic, reference)
            spot = (
                max(a, b) * mm <= 3.35
                and min(a, b) >= 0.45 * max(a, b)
                and cv.mean(gray[y : y + b, x : x + a], mask=local)[0]
                < 0.55 * cv.mean(base[y : y + b, x : x + a], mask=local)[0]
            )
            found.append(
                dict(
                    spot=spot,
                    box=list(box),
                    kind=kind,
                    reason=reason,
                    mm=round(max(a, b) * mm, 3),
                )
            )
    found.sort(key=lambda d: d["mm"], reverse=True)
    kinds = [d["kind"] for d in found]
    label = " + ".join(dict.fromkeys(LABELS[k] for k in kinds)) or (
        "İz bulunmadı" if area else "Kumaş seçilemedi"
    )
    return dict(
        spots=[d["box"] for d in found if d["spot"]],
        boxes=[d["box"] for d in found],
        kinds=kinds,
        items=found,
        label=label,
        fraction=area / (w * h),
        clipped=bool(np.any(fabric[:, 0]) or np.any(fabric[:, -1])),
        ms=(perf_counter() - start) * 1000,
    ), interior


def overlay(im, result, mask):
    preview = im.copy()
    preview[mask == 0] = (27, 31, 36)
    contours, _ = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cv.drawContours(preview, contours, -1, (122, 218, 94), max(1, im.shape[1] // 800))
    for d in result["items"]:
        color = {
            "spot": (0, 211, 255),
            "hole": (20, 70, 255),
            "paint": (255, 165, 45),
            "unknown": (226, 112, 217),
        }[d["kind"]]
        x, y, w, h = d["box"]
        cv.rectangle(
            preview,
            (x - 3, y - 3),
            (x + w + 2, y + h + 2),
            color,
            max(1, im.shape[1] // 800),
        )
    return preview
