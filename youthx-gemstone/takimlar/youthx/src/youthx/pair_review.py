"""Optional Color v2 abstention rules. Never assign a new defect class."""
import numpy as np

from youthx.black_spots import black_spots


def _near(a, b):
    return max(abs(i-j) for i, j in zip(a, b)) <= 2


def _local_score(channel, peak):
    y, x = peak
    window = channel[max(0,y-2):y+3, max(0,x-2):x+3]
    top = np.sort(window.ravel())[-2:]
    return float(1 / (1 + np.exp(-np.clip(top.mean(), -50, 50))))


def _dark_patch(area, peak):
    """Look for broad neutral shading and near-black flat objects on light cloth."""
    h, w = area.shape[:2]
    y, x = peak
    crop = area[max(0,y-2)*h//14:(y+3)*h//14, max(0,x-2)*w//14:(x+3)*w//14]
    if min(crop.shape[:2]) < 6:
        return ""
    reference = float(np.median(area[::4, ::4, 1]))
    if reference < 90:
        return ""
    rgb = crop.astype(np.float32)
    gray = rgb.mean(axis=2)
    neutral = np.ptp(rgb, axis=2) < 22
    black = neutral & (gray < .29 * reference)
    if black.mean() > .18 and gray[black].std() < 9:
        return "Koyu alan · Nesne veya delik kontrolü"
    dark = neutral & (gray < .78 * reference)
    if dark.mean() > .38 and np.median(gray[dark]) > .40 * reference:
        # A soft transition over much of the candidate can be a shadow.
        gradient = np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean()
        if gradient < 5:
            return "Gölge olasılığı · Işığı kontrol edin"
    return ""


class PairReview:
    def __init__(self):
        self.previous = None
        self.spots = ()

    def check(self, frame, area, logits, scores, thresholds, decision):
        previous, self.previous = self.previous, None
        self.spots = ()
        if decision.error:
            return decision.error
        if frame.surface != "fabric":
            return "Yüzeyi doğrulayın · Kalibrasyonu kontrol edin"
        hole, spray, ink, obstruction = scores
        paint = 1 if spray >= ink else 2
        peaks = [np.unravel_index(c.argmax(), c.shape) for c in logits.transpose(2,0,1)]
        self.spots = black_spots(area)
        if not decision.hits:
            if obstruction >= .45:
                return "Olası nesne · Tekrar gösterin"
            if self.spots:
                return "Siyah nokta adayı · Tekrar inceleyin"
            if max(hole-thresholds[0], max(spray, ink)-thresholds[1]) >= -.04:
                return "Sınırda iz · Tekrar gösterin"
            return ""
        if len(decision.hits) > 1:
            # A global abstention would hide the other, independent alarm.
            return ""
        channel = 0 if decision.flags[0] else paint
        peak = peaks[channel]
        strength = scores[channel]
        if _local_score(logits[:,:,3], peak) >= .40:
            return "Olası nesne · Kumaşı tekrar gösterin"
        competitors = (1, 2) if channel == 0 else (0,)
        for other in competitors:
            rival = _local_score(logits[:,:,other], peak)
            if rival >= thresholds[int(other != 0)] - .10 and rival >= strength - .12:
                return "Delik veya boya belirsiz · Tekrar gösterin"
        if _local_score(logits[:,:,channel], peak) < thresholds[int(channel != 0)] - .10:
            return "Dağınık iz · Tekrar gösterin"
        if channel != 2:
            warning = _dark_patch(area, peak)
            if warning:
                return warning
        self.previous = (frame.captured, channel, peak)
        if previous:
            stamp, old, location = previous
            if (0 < frame.captured-stamp <= 3 and _near(location, peak)
                    and (old == 0) != (channel == 0)):
                return "İz türü değişti · Kumaşı sabit tutun"
        return ""
