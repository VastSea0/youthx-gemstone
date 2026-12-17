"""Analytic camera on a moving jersey plane. All lengths in mm, times in s
except exposure and rolling readout (ms). Radiometry is an estimated proxy.
IMX477 active dimensions: https://www.raspberrypi.com/documentation/accessories/camera.html
Loop anatomy: https://repository.lib.ncsu.edu/bitstreams/68542e33-cd8c-4c25-aa60-d75f8622860e/download#page=41
"""

from functools import lru_cache
from math import cos, sin, radians, pi
from zlib import crc32

import cv2 as cv
import numpy as np


def geometry(p):
    w = int(p.get("res", 1920))
    # Full-width 16:9 crop, paraxial thin lens at infinity focus.
    return (
        w,
        round(w * 9 / 16),
        p.get("sensor", 6.287) * p.get("height", 130) / p.get("lens", 6) / w,
    )


@lru_cache(maxsize=4)
def _knit(seed, back, yarn):
    """32×40 stitches per tile. Height-derived yarn relief and fiber flecks."""
    rng = np.random.default_rng(seed)
    n = 768
    yy, xx = np.indices((n, n), dtype="f")

    def field(k):
        return cv.resize(
            rng.standard_normal((k, k), dtype="f"), (n, n), interpolation=cv.INTER_CUBIC
        )

    u = xx / 24 + 0.045 * field(13) + 0.014 * field(80)
    v = yy / 19.2 + 0.055 * field(17) + 0.019 * field(75)
    a, b = abs(u % 1 - 0.5), v % 1
    # Front: two sloping legs meeting near the tail. Reverse: alternating
    # offset arches of the needle head and sinker loop.
    if back:
        d = np.minimum(
            abs(b - 0.14 - 1.4 * a * a), abs(b - 0.86 + 1.4 * (0.5 - a) ** 2)
        )
    else:
        d = abs(a - (0.365 - 0.27 * b))
    r = np.maximum(0.05, yarn * (0.195 + 0.014 * field(42)))
    z = np.sqrt(np.maximum(0, 1 - (d / r) ** 2))
    micro = 4 * field(180) + 4 * field(n) + 2 * field(14)
    fiber = np.sin(95 * d + 8 * b + field(66))
    grey = (
        191
        + 37 * z
        + 29 * cv.Sobel(z, cv.CV_32F, 1, 0, scale=0.125)
        + micro
        + 4 * fiber
    )
    return np.clip(grey, 0, 255).astype("uint8")


@lru_cache(maxsize=8)
def _filtered(seed, back, yarn, sigma):
    tile = _knit(seed, back, yarn)
    return cv.GaussianBlur(tile, (0, 0), sigma) if sigma >= 0.35 else tile


def _surface(p, x, lateral, v, t):
    """Inverse projection and rolling readout on a reduced distortion grid."""
    w, h, mm = geometry(p)
    g = p.get
    a = radians(g("angle", 0))
    # Use cell centers so cv.resize preserves the calibrated scale.
    nx, ny = min(256, w), min(144, h)
    tx = (np.arange(nx, dtype="f")[None, :] + 0.5) / nx - 0.5
    ty = (np.arange(ny, dtype="f")[:, None] + 0.5) / ny - 0.5
    rad = 4 * (tx**2 + (ty * h / w) ** 2)
    scale = mm * (1 + rad * g("distortion", 0))
    shake = g("shake", 0) * sin(t * 92)
    u = (
        tx * w * scale * cos(a)
        - ty * h * scale * sin(a)
        + g("camX", 0)
        - lateral
        + shake
    )
    y = ty * h * scale * cos(a) + tx * w * scale * sin(a) + g("camY", 0) - 0.5 * shake
    row = ty * g("rolling", 10) * 0.001
    tension = g("tension", 1)
    slack = max(0, 1 - tension)
    sx = max(0.5, 1 - g("weft", 0.035) * (tension - 1))
    sy = 1 + g("warp", 0.09) * (tension - 1)
    u /= sx
    longitudinal = (y - v * row) / sy - x
    crease = np.sin(u * 0.55 + longitudinal * 0.19 + np.sin(0.16 * longitudinal))
    u += slack * 1.4 * crease
    # Relative LED fields, oblique angle, ambient and moving occluder.
    led = (
        0.34 * g("ledLeft", 1) * (1 - tx)
        + 0.34 * g("ledRight", 1) * (1 + tx)
        + 0.20 * g("ledTop", 1)
    )
    hz = g("hz", 100)
    pulse = np.sinc(hz * g("exposure", 5) * 0.001) * g("flicker", 0)
    mod = 1 + float(pulse) * np.sin(2 * pi * hz * (t + row))
    intensity = (
        g("ambientLight", 0.12)
        + g("light", 1) * mod * led
        + g("external", 0) * (tx + 0.5)
    )
    intensity *= 1 - g("vignette", 0.06) * rad
    intensity *= 1 - 0.82 * g("shadow", 0) * np.exp(
        -(((tx + 0.21 * ty - 0.28 * sin(t * 2)) / 0.135) ** 2)
    )
    intensity *= 1 - 0.45 * slack * np.maximum(crease, 0) ** 4
    intensity *= (
        g("gain", 1) * g("exposure", 5) / 5 * (1 + 0.6 * g("ae", 0) * sin(8 * t))
    )
    return (cv.resize(field, (w, h)) for field in (u, longitudinal, intensity))


def placement(p, state, defects, size, point=None, randomize=False):
    """Map a preview click (normalized) to the same material grid used to render."""
    if p.get("res") not in (320, 640, 960, 1280, 1920):
        raise ValueError("Çözünürlük")
    w, h, mm = geometry(p)
    u, y, _ = _surface(p, *(state[k] for k in ("x", "lateral", "v", "t")))
    if point is not None:
        a, b = point
        if not (0 <= a <= 1 and 0 <= b <= 1):
            return None
        i, j = min(h - 1, int(b * h)), min(w - 1, int(a * w))
        if abs(u[i, j]) > p["width"] / 2:
            return None
        return dict(x=-float(y[i, j]), y=float(u[i, j]))

    # Search from the optical axis outwards. Leave room for neighbouring marks.
    step = max(1, min(h, w) // 48)
    rows = np.arange(h // 2 % step, h, step)
    cols = np.arange(w // 2 % step, w, step)
    i, j = np.meshgrid(rows, cols, indexing="ij")
    dx, dy = -y[i, j], u[i, j]
    margin = min(size / (2 * mm) + 2, h * 0.45)
    valid = (np.minimum.reduce((i, j, h - i, w - j)) >= margin) & (
        abs(dy) <= (p["width"] - size) / 2
    )
    for d in defects:
        gap = (size + d["size"] * max(1, d.get("aspect", 1))) / 2 + max(2, 6 * mm)
        valid &= (dx - d["x"]) ** 2 + (dy - d["y"]) ** 2 > gap**2
    if not valid.any():
        return None
    distance = (i - h // 2) ** 2 + (j - w // 2) ** 2
    if randomize:
        index = np.random.default_rng().choice(np.flatnonzero(valid))
    else:
        index = np.argmin(np.where(valid, distance, np.inf))
    return dict(x=float(dx.flat[index]), y=float(dy.flat[index]))


def _mark(image, substrate, u, y, d, mm):
    """Alpha coverage on the material. Return a clipped mask for evaluation."""
    r = float(d["size"]) / 2
    if r <= 0:
        return
    kind = d["kind"]
    aspect = d.get("aspect", 0.08 if kind in ("thread", "thin") else 1)
    angle = radians(d.get("angle", 0))
    cx, cy = d["y"], -d["x"]
    rough = d.get("roughness", 0 if kind == "spot" else 0.125)
    reach = r * max(1, aspect) * (1 + rough * 2) + mm
    bounds = cv.bitwise_and(
        cv.inRange(u, cx - reach, cx + reach), cv.inRange(y, cy - reach, cy + reach)
    )
    j, i, w, h = cv.boundingRect(bounds)
    if not w:
        return
    roi = np.s_[i : i + h, j : j + w]
    dx, dy = u[roi] - cx, y[roi] - cy
    du = (dx * cos(angle) + dy * sin(angle)) / r
    dv = (dy * cos(angle) - dx * sin(angle)) / r
    if kind == "thread":
        du += 0.14 * np.sin(5 * dv)
    rho = np.hypot(du / aspect, dv)
    theta = np.arctan2(dv, du)
    phase = crc32(str(d["id"]).encode()) % 100
    edge = 1 + rough * (
        0.55 * np.sin(5 * theta + phase)
        + 0.32 * np.cos(11 * theta - phase)
        + 0.15 * np.sin(43 * theta)
    )
    if kind == "hole":
        # Short broken strands encroach from irregular lip.
        edge -= 0.18 * np.maximum(0, np.sin(54 * theta + phase)) ** 14
    feather = max(mm / r, d.get("softness", 0.4 if kind in ("paint", "oil") else 0.02))
    alpha = np.clip(0.5 + (edge - rho) / feather, 0, 1)
    if kind == "spot" and r < 1.5 * mm and not rough and aspect == 1:
        # Integrate over each pixel. Never inflate a small spot to one pixel.
        alpha.fill(0)
        for q in (np.arange(16) + 0.5) / 16 - 0.5:
            half = np.sqrt(np.maximum(0, r * r - (dy + float(q) * mm) ** 2))
            alpha += np.maximum(
                0, np.minimum(dx + mm / 2, half) - np.maximum(dx - mm / 2, -half)
            ) / (16 * mm)
        alpha = np.minimum(1, alpha)
    tile = image[roi]
    if kind == "hole":
        pigment = substrate[roi]
    elif kind == "object":
        pigment = (14 + 38 * np.maximum(0, -du) ** 4 + 7 * dv)[..., None]
        if d.get("screw"):
            pigment += (44 * np.exp(-((rho - 0.84) ** 2) / 0.002))[..., None]
            pigment[(np.minimum(abs(du), abs(dv)) < 0.13) & (rho < 0.64)] = 4
    elif kind == "thin":
        pigment = 0.6 * tile + 0.4 * substrate[roi]
    else:
        colors = {
            "blue": (0.68, 0.24, 0.09),
            "red": (0.09, 0.13, 0.72),
            "gray": (0.48, 0.48, 0.48),
            "black": (0.085, 0.085, 0.085),
        }
        color = (
            (0.61, 0.76, 0.81)
            if kind == "oil"
            else colors.get(d.get("color", "black"), colors["black"])
        )
        pigment = tile * np.array(color, dtype="f")
    tile[:] = tile + (pigment - tile) * (alpha[..., None] * d.get("density", 1))
    return roi, alpha


def _truth(masks, occluded, mm):
    truth = []
    for d, (roi, alpha) in reversed(masks):
        free = alpha * (1 - occluded[roi])
        if d["kind"] == "object":
            np.maximum(occluded[roi], alpha, out=occluded[roi])
        j, i, w, h = cv.boundingRect((free > 0.001).astype("uint8"))
        if w:
            diameter = float(d["size"] / mm)
            area = (
                pi
                * (diameter / 2) ** 2
                * d.get("aspect", 0.08 if d["kind"] in ("thread", "thin") else 1)
            )
            truth.append(
                dict(
                    id=d["id"],
                    kind=d["kind"],
                    box=[j + roi[1].start, i + roi[0].start, w, h],
                    visible=min(1.0, float(free.sum()) / area),
                    size=d["size"],
                    diameter_px=diameter,
                )
            )
    return truth[::-1]


def _sensor(frame, p, v, t, seed):
    w, h, mm = geometry(p)
    g = p.get
    blur = abs(v) * g("exposure", 5) * 0.001 / mm
    if blur > 1:
        steps = min(501, int(blur / 2 + 0.5) * 2 + 1)
        kernel = np.zeros((steps, steps), dtype="f")
        a = radians(g("angle", 0))
        end = (round(steps // 2 * (1 + sin(a))), round(steps // 2 * (1 + cos(a))))
        cv.line(kernel, end, (steps - 1 - end[0], steps - 1 - end[1]), 1)
        frame = cv.filter2D(frame, -1, kernel / kernel.sum())
    focus = g("focus", 130)
    lens = g("lens", 6)
    # Circle of confusion projected into output pixels (estimated f/2.8).
    sigma = (
        abs(focus - g("height", 130))
        * lens
        / (max(1, focus - lens) * g("fstop", 2.8) * mm * 4)
    )
    if sigma > 0.25:
        frame = cv.GaussianBlur(frame, (0, 0), min(20, sigma))
    if g("dust", 0):
        cv.circle(
            frame, (w * 3 // 8, h // 2), max(1, w // 185), (33, 33, 33), -1, cv.LINE_AA
        )
    if g("sharpness", 0):
        s = g("sharpness")
        frame = cv.addWeighted(frame, 1 + s, cv.GaussianBlur(frame, (0, 0), 1), -s, 0)
    if g("noise", 1):
        rng = np.random.default_rng((int(seed) + round(10000 * t)) % (2**32))
        level = np.sqrt(
            0.033 * cv.cvtColor(frame, cv.COLOR_BGR2GRAY) + g("gain", 1) ** 2
        )
        noise = rng.standard_normal((h, w), dtype="f") * level * g("noise", 1)
        cv.add(frame, cv.merge([noise] * 3), dst=frame, dtype=cv.CV_8U)
    if g("contrast", 1) != 1 or g("gamma", 1) != 1:
        lut = ((np.arange(256) / 255) ** (1 / g("gamma", 1)) - 0.5) * g(
            "contrast", 1
        ) + 0.5
        frame = cv.LUT(frame, (lut.clip(0, 1) * 255).astype("uint8"))
    if g("dead", 0):
        frame[h // 3, w // 2] = 0
    if g("hot", 0):
        frame[h // 2, w // 3] = 255
    if g("corrupt", 0):
        frame[h // 3 : h // 2] = np.roll(frame[h // 3 : h // 2], w // 5, axis=1)
    if g("jpeg", 100) < 100:
        frame = cv.imdecode(
            cv.imencode(".jpg", frame, [cv.IMWRITE_JPEG_QUALITY, int(g("jpeg"))])[1],
            cv.IMREAD_COLOR,
        )
    return frame


def render(p, defects, x, lateral, v, t, seed, *, sensor_seed=None):
    """Return raw BGR8 frame and separate geometric annotations before PSF."""
    w, h, mm = geometry(p)
    g = p.get
    u, y, light = _surface(p, x, lateral, v, t)
    freq = 24 / g("pitch", 0.6)
    tile = _filtered(
        int(seed) % (2**32),
        g("back", False),
        g("yarn", 1),
        min(15, round(0.33 * mm * freq, 1)),
    )
    gray = cv.remap(
        tile, u * freq, y * freq, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP
    )
    cloth = cv.transform(
        gray.astype("f"), np.array([[0.895], [0.985], [1.04]], dtype="f")
    )
    if g("backlight", 0):
        cloth += 18 * g("backlight", 0)
    substrate = np.full((h, w, 1), g("substrate", 18), dtype="f")
    if g("backlight", 0):
        substrate += 235 * g("backlight", 0) / np.maximum(0.08, light[..., None])
    masks = []
    for d in sorted(defects, key=lambda d: d["kind"] == "object"):
        mask = _mark(cloth, substrate, u, y, d, mm)
        if mask is not None:
            masks.append((d, mask))
    outside = abs(u) > g("width", 150) / 2
    if outside.any():
        cloth[outside] = substrate[outside]
    blocked = outside.astype("f")
    if g("hand", 0):
        hand = np.zeros_like(blocked)
        center = int(w * (0.1 + 0.14 * sin(t * 4)))
        for k in range(4):
            cv.ellipse(
                hand,
                (center - k * w // 32, h * (3 + k) // 9),
                (w // 4, h // 15),
                -8,
                0,
                360,
                1,
                -1,
            )
        cloth[hand > 0] = [115, 156, 195]
        blocked = np.maximum(blocked, hand)
    truth = _truth(masks, blocked, mm)
    cv.multiply(cloth, cv.merge([light] * 3), dst=cloth)
    if g("wb", 1) != 1:
        cloth *= np.array([1 / g("wb", 1), 1, g("wb", 1)], dtype="f")
    frame = np.clip(cloth, 0, 255).astype("uint8")
    return _sensor(frame, p, v, t, seed if sensor_seed is None else sensor_seed), truth
