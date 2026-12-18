"""Full-frame jersey inspection. Inputs are pixels and camera scale only."""

from time import perf_counter
from functools import lru_cache
import cv2 as cv
import numpy as np

LABELS = {
    "spot": "Nokta adayı",
    "hole": "Delik",
    "paint": "Boya",
    "unknown": "Belirsiz iz",
}


def has_weave(gray):
    """A dim plate can be bright enough to pass the intensity gate.
    Check for repeating texture away from the main illumination gradient.
    """
    h, w = gray.shape
    if min(w, h) < 64:
        return False
    radius = min(64, w // 8, h // 4)
    for x in (w // 2, w // 4, 3 * w // 4):
        tile = gray[h // 2 - radius : h // 2 + radius, x - radius : x + radius].astype(
            np.float32
        )
        detail = np.clip(tile - cv.blur(tile, (17, 17)), -10, 10)
        energy = float(np.mean(detail * detail))
        threshold = max(0.45, 0.09 * energy)
        # Ignore short-range sensor and JPEG correlations.
        for axis in (detail, detail.T):
            if any(np.mean(axis[k:] * axis[:-k]) > threshold for k in range(3, 16)):
                return True
    return False


def fabric_mask(gray):
    """Estimate the outer textile boundary, preserving dark internal openings."""
    h, w = gray.shape
    bright = float(np.percentile(gray[::6, ::6], 90))
    mask = np.zeros_like(gray)
    if bright < 48 or (bright < 125 and not has_weave(gray)):
        return mask
    smooth = cv.GaussianBlur(gray, (5, 5), 0)
    # A brighter support lifts edge pixels toward the background cutoff.
    sides = gray[::8, [0, -1]]
    plate = np.percentile(sides, 25)
    cutoff = 0.56 if w >= 1280 and 0.28 * bright < plate < 0.65 * bright else 0.49
    light = cv.threshold(smooth, max(38, bright * cutoff), 255, cv.THRESH_BINARY)[1]
    contours, _ = cv.findContours(light, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if cv.contourArea(c) >= 0.045 * w * h:
            cv.drawContours(mask, [c], 0, 255, -1)
    # A shadow can join opposite frame edges. Restore enclosed dark
    # spans between the two sides of a single continuous textile web.
    sample = mask[::8, ::4]
    if w >= 1280 and np.any(
        np.count_nonzero(sample[:, 1:] > sample[:, :-1], axis=1) + (sample[:, 0] > 0)
        > 1
    ):
        left = np.argmax(mask, axis=1)
        right = w - np.argmax(mask[:, ::-1], axis=1)
        spans = right - left
        holes = spans - np.count_nonzero(mask, axis=1)
        # Preserve genuine gaps in the web. Bridge only a shallow trough,
        # never a dark region with an abrupt step to the support.
        rows = np.flatnonzero((holes > 0) & (holes < 0.28 * spans))
        if rows.size:
            stripe = rows[:: max(1, len(rows) // 24)]
            limits = np.arange(0, w, 4)
            middle = (limits[None, :] >= left[stripe, None]) & (
                limits[None, :] < right[stripe, None]
            )
            trough = smooth[stripe, ::4][middle & (mask[stripe, ::4] == 0)]
            # Reject a hard cut through the web even if the plate is lit.
            profile = smooth[stripe].astype(np.int16)
            transitions = np.abs(np.diff(profile, axis=1))
            left_edge = left[stripe, None] + 4
            right_edge = right[stripe, None] - 4
            indices = np.arange(w - 1)
            inside = (indices >= left_edge) & (indices < right_edge)
            rapid = np.any((transitions > 0.12 * bright) & inside, axis=1)
            if (
                trough.size
                and np.median(trough) > max(36, 0.34 * bright)
                and rapid.mean() < 0.5
            ):
                for y in rows:
                    mask[y, left[y] : right[y]] = 255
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


def edge_strength(gray, contour):
    """Estimate edge steepness relative to the mark's diameter and contrast."""
    x, y, w, h = cv.boundingRect(contour)
    if min(w, h) < 14 or min(w, h) < 0.65 * max(w, h):
        return None
    a, b = max(x - 6, 0), max(y - 6, 0)
    patch = gray[b : y + h + 6, a : x + w + 6]
    inside = np.zeros_like(patch)
    cv.drawContours(inside, [contour], 0, 255, -1, offset=(-a, -b))
    boundary = cv.subtract(cv.dilate(inside, None), cv.erode(inside, None))
    core = patch[cv.erode(inside, None, iterations=3) > 0]
    outside = patch[cv.dilate(inside, None, iterations=4) == 0]
    if min(core.size, outside.size) < 16 or not boundary.any():
        return None
    contrast = float(np.median(outside)) - float(np.median(core))
    if contrast < 35:
        return None
    grad = cv.magnitude(
        cv.Sobel(patch, cv.CV_32F, 1, 0), cv.Sobel(patch, cv.CV_32F, 0, 1)
    )
    return float(np.percentile(grad[boundary > 0], 85)) * min(w, h) / (8 * contrast)


def directional_edge(gray, box):
    """Compare edge steepness across and along fabric travel."""
    x, y, w, h = box
    if min(w, h) < 15 or max(w, h) > 45:
        return None
    tile = gray[max(0, y - 2) : y + h + 2, max(0, x - 2) : x + w + 2]
    lo, hi = np.percentile(tile, (10, 90))
    if hi - lo < 40:
        return None
    gx = np.percentile(np.abs(cv.Sobel(tile, cv.CV_32F, 1, 0)), 97)
    gy = np.percentile(np.abs(cv.Sobel(tile, cv.CV_32F, 0, 1)), 97)
    return gx / (gy + 0.01), gx / (hi - lo)


def describe(im, region, box, mm, chromatic, reference, strength, directional):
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
    # Camera sees fabric travel mainly along the vertical axis. A sharp
    # horizontal transition can survive even when travel softens the ends.
    ratio, horizontal = directional or (0, 0)
    motion_blur = ratio > 2 and horizontal > 1.95
    if strength is not None and reference is not None:
        # In a small, dark JPEG region the quantised chroma can be
        # less reliable than the transition across its boundary.
        residual = (r - b) - reference * value
        if (
            directional
            and ratio < 1.85
            and horizontal < 2.1
            and strength < 0.27 * min(w, h)
            and strength < 6.4
            and value < 32
            and color > 0.035 * value
        ):
            return "paint", "Geniş ton geçişi ve renkli çekirdek"
        if (
            strength > 0.30 * min(w, h)
            and strength > 6.8
            and -3.1 < residual <= 0.04 * value
            and value < 45
            and (chromatic or abs(reference) > 0.04 or color > 0.05 * value)
        ):
            return "hole", "Keskin sınır ve düşük renk sapması"
    if reference is not None and abs(reference) > 0.04:
        # Relative chroma is more stable than absolute neutrality under
        # changes of white balance. Avoid extrapolating from weak signals.
        residual = (r - b) - reference * value
        # At low intensities JPEG can move chroma by one or two levels.
        # Require a sharp transition and a small colour residual together.
        if (
            strength is not None
            and strength > min(w, h) * 0.24
            and strength > 8
            and abs(residual) < max(1.45, 0.055 * value)
            and residual < 0.125 * value
        ):
            return "hole", "Keskin sınır ve zeminle uyumlu çekirdek"
        if (
            strength is not None
            and not motion_blur
            and strength < 0.25 * min(w, h)
            and strength < 12
            and residual > 0
        ):
            return "paint", "Yumuşak kenar ve kumaşa yakın renk"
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
        if (
            reference is None
            and strength is not None
            and strength > 10
            and color > 0.06 * value
            and b > r
            and strength > 0.31 * min(w, h)
        ):
            return "hole", "Soğuk renk kayması ve keskin sınır"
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


def compact_dip(gray, x, y, w, h):
    # Smoothing expands one dead sensor pixel into a 2x2 blob. Check for
    # supporting neighbours in the original, relative to local noise.
    a, b = max(0, x - 6), max(0, y - 6)
    patch = gray[b : y + h + 5, a : x + w + 5]
    inner = gray[max(0, y - 1) : y + h, max(0, x - 1) : x + w]
    ring = np.ones_like(patch, dtype=bool)
    ring[max(0, y - b - 1) : y - b + h, max(0, x - a - 1) : x - a + w] = False
    samples = patch[ring]
    if len(samples) < 12:
        return False
    level = float(np.median(samples))
    sigma = 1.4826 * np.median(np.abs(samples - level))
    # JPEG ringing around one dead pixel can produce weak neighbours.
    # Require a second sample with comparable attenuation.
    low = inner < level - max(
        0.235 * level, 3.6 * sigma, 18, (level - float(inner.min())) / 3
    )
    return bool(np.any(low[1:] & low[:-1]) or np.any(low[:, 1:] & low[:, :-1]))


@lru_cache(maxsize=4)
def contrast_table(fraction, minimum):
    levels = np.arange(256, dtype=np.uint8)
    return np.maximum(cv.convertScaleAbs(levels, alpha=fraction), minimum)


def contrast_mask(signal, background, fraction, minimum, mask):
    """Both operands are binary images. Avoid a separate masked copy."""
    threshold = cv.LUT(background, contrast_table(fraction, minimum))
    candidate = cv.compare(signal, threshold, cv.CMP_GT)
    return cv.bitwise_and(candidate, mask, dst=candidate)


def add_small_spots(gray, mask, mm, found):
    """Look for compact dips lost to motion blur. Reject isolated dead pixels."""
    smooth = cv.blur(gray, (2, 2))
    upper = cv.morphologyEx(smooth, cv.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    dip = cv.subtract(upper, smooth)
    seeds = contrast_mask(dip, upper, 0.265, 22, mask)
    candidates, _ = cv.findContours(seeds, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    if not candidates:
        return
    excluded = cv.bitwise_not(mask)
    for d in found:
        x, y, w, h = d["box"]
        cv.rectangle(excluded, (x - 5, y - 5), (x + w + 5, y + h + 5), 255, -1)
    for c in candidates:
        x, y, w, h = cv.boundingRect(c)
        if max(w, h) > 7 or w * h < 3 or min(w, h) < 0.18 * max(w, h):
            continue
        if excluded[max(0, y - 3) : y + h + 3, max(0, x - 3) : x + w + 3].any():
            continue
        support = cv.countNonZero(seeds[y : y + h, x : x + w])
        if support < 3:
            continue
        if not compact_dip(gray, x, y, w, h):
            continue
        found.append(
            dict(
                spot=True,
                box=[x, y, w, h],
                kind="spot",
                reason="Yerel kontrastı yüksek küçük iz",
                mm=round(max(w, h) * mm, 3),
            )
        )


def scan(im, mm):
    start = perf_counter()
    gray = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    h, w = gray.shape
    fabric = fabric_mask(gray)
    # A box is accepted only if its full boundary neighbourhood is
    # textile. Use this effective mask for display and coverage too.
    # At high resolution reserve one additional boundary pixel for the
    # optical transition between the cloth and the support.
    side = 5 if w >= 1280 else 3
    interior = cv.erode(fabric, np.ones((side, side), np.uint8))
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
        dark = contrast_mask(signal, base, 0.43, 32, fabric)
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
            if max(a, b) <= 4 and n <= 5 and not compact_dip(gray, x, y, a, b):
                continue
            if (
                halo is not None
                and max(a, b) * mm < 1.2
                and halo[y + b // 2, x + a // 2]
            ):
                patch = gray[y : y + b, x : x + a]
                background = cv.mean(base[y : y + b, x : x + a], mask=local)[0]
                # Motion and antialiasing dilute the mean of tiny spots.
                # A dark core with multiple pixels remains reliable beside
                # a larger mark. Weak detached edge fragments lack one.
                if cv.mean(patch, mask=local)[0] > 0.28 * background:
                    core = (local > 0) & (patch < 0.20 * background)
                    if np.count_nonzero(core) < 2:
                        continue
            strength = edge_strength(gray, c)
            kind, reason = describe(
                im,
                local,
                box,
                mm,
                chromatic,
                reference,
                strength,
                directional_edge(gray, box),
            )
            spot = (
                max(a, b) * mm <= 3.35
                and min(a, b) >= 0.45 * max(a, b)
                and cv.mean(gray[y : y + b, x : x + a], mask=local)[0]
                < 0.55 * cv.mean(base[y : y + b, x : x + a], mask=local)[0]
            )
            if kind == "spot" and not spot:
                # Short streaks can be produced by motion during exposure.
                spot = max(a, b) <= 7 and compact_dip(gray, x, y, a, b)
                if not spot:
                    kind, reason = "unknown", "Uzamış koyu iz"
            found.append(
                dict(
                    spot=spot,
                    box=list(box),
                    kind=kind,
                    reason=reason,
                    mm=round(max(a, b) * mm, 3),
                )
            )
        if mm <= 0.13:
            add_small_spots(gray, interior, mm, found)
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
