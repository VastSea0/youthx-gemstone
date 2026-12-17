"""Find localized dark candidates in the original RGB crop, before model resizing."""
import numpy as np

from youthx.inspection import _mean_along, _regions


def black_spots(area):
    """Return up to six ROI-relative boxes. Contrast is not a class probability."""
    h, w = area.shape[:2]
    if min(h, w) < 16:
        return ()
    rgb = area.astype(np.float32)
    gray = rgb.mean(axis=2)
    radius = max(5, min(15, round(min(h, w) / 16)))
    local = _mean_along(_mean_along(gray, radius, 0), radius, 1)
    drop = local - gray
    # Adapt to weave and exposure while keeping isolated hot/dead pixels out.
    noise = float(np.median(np.abs(drop[::2, ::2])))
    mask = ((drop > max(32., 4.5 * noise)) & (gray < .65 * local)
            & (np.ptp(rgb, axis=2) <= 36) & (local >= 75))
    if not mask.any():
        return ()
    # Require a 2x2 core before run grouping, removing thin yarn and dust noise.
    core = mask[:-1,:-1] & mask[1:,:-1] & mask[:-1,1:] & mask[1:,1:]
    if not core.any() or core.mean() > .12:
        return ()
    groups = _regions(mask, drop, 48, min_area=5, min_span=3)
    candidates = []
    for box in groups:
        l, t, r, b = box.left, box.top, box.right, box.bottom
        dx, dy = r-l, b-t
        if max(dx, dy) > min(radius*2, 2.5 * min(dx, dy)):
            continue
        if min(l, t, w-r, h-b) < 2 or not core[t:b-1,l:r-1].any():
            continue
        inside = mask[t:b,l:r]
        if inside.mean() < .42:
            continue
        # A spot must be surrounded by visibly lighter fabric on every side.
        level = float(gray[t:b,l:r][inside].mean())
        sides = (gray[t-2:t,l:r], gray[b:b+2,l:r], gray[t:b,l-2:l], gray[t:b,r:r+2])
        if min(float(side.mean()) for side in sides) < level + 35:
            continue
        candidates.append(box)
    # Repeated, similarly sized marks can be the fabric pattern itself.
    if len(candidates) > 6:
        typical = np.median([box.contrast for box in candidates])
        candidates = [box for box in candidates if box.contrast > typical + 32]
    return tuple(sorted(candidates, key=lambda box: -box.contrast)[:6])
