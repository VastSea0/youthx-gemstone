"""Reduced-order fabric transport and virtual timing. mm, s, radians, °C.

All physical coefficients and thermal parameters are estimates. This module has
no image, label, classifier, motor-driver or real-time clock dependency.
"""

from collections import deque
from math import exp, pi, radians, sin, sqrt, tan, trunc
from random import Random


def clamp(value, lo, hi):
    return max(lo, min(value, hi))


class Machine:
    H = 1 / 120

    def __init__(self):
        self.x = self.lateral = self.a = self.b = self.v = self.drive = 0.0
        self.tick = 0
        self.t = self.remainder = 0.0
        self.sag = self.sag_rate = self.strain = 0.0
        self.pending = self.step_fraction = 0.0
        self.stop_at = None
        self.temp = None
        self.timeline = deque()
        self.busy = self.event = None
        self.next_frame = self.ready = 0.0
        self.drops = self.decisions = self.steps = 0
        self.rng = None

    def stop(self):
        if self.stop_at is None:
            self.stop_at = self.t, self.x, self.drive

    def resume(self):
        self.stop_at = None

    def drag(self, dx, dy):
        self.pending += dx
        self.lateral += dy

    def _radii(self):
        # Conservation of wound cross-sectional area per unit width.
        delta = self.thickness * self.x / pi
        self.r1 = sqrt(max(self.core**2, (self.core + self.wrap) ** 2 - delta))
        self.r2 = sqrt(max(self.core**2, self.core**2 + delta))

    def _move(self, dx, p):
        left, right = self.r1, self.r2
        limit = pi * (self.wrap**2 + 2 * self.core * self.wrap) / self.thickness
        # A free leader allows manual reverse travel before winding begins.
        if self.x + dx > limit:
            dx = max(0, limit - self.x)
            self.v = self.drive = 0.0
        self.x += dx
        self._radii()
        self.a += 2 * dx / (left + self.r1)
        self.b += 2 * dx / (right + self.r2)
        self.lateral += tan(radians(p.get("misalignment", 0))) * dx

    def _drive(self, p):
        g, h = p.get, self.H
        speed = clamp(g("speed", 1) * 10, 0, 300)
        target = speed * clamp(g("direction", 0), -1, 1)
        motor = g("mode") == "motor"
        phase = (self.t + g("seed", 42) * 0.01) % 15
        force = g("tension", 1)
        if g("mode") == "human":
            pull = 1 + 0.12 * sin(3 * phase) + 0.04 * sin(60 * phase)
            if 4 < phase < 5:
                pull = 0
            elif 5 <= phase < 5.7:
                pull = -0.5
            elif 9 < phase < 9.6:
                pull = 2.2
                force *= 2
            elif 11 < phase < 13:
                force *= 0.4
            target = clamp(speed * pull, -300, 300)
            self.lateral += h * (2 * sin(2 * pi * phase / 15) + 0.3 * sin(58 * phase))
        friction = max(0, g("friction", 0.05))
        if motor:
            gear = max(0.01, g("gear", 1))
            cap = self.r2 * 2 * pi * g("rpm", 60) / (60 * gear)
            if g("adaptive", 0):
                fov = (
                    g("height", 130)
                    * g("sensor", 6.287)
                    / max(0.1, g("lens", 6))
                    * 9
                    / 16
                )
                cap = min(cap, 0.75 * fov / max(self.interval / 1000, 0.001))
            target = clamp(target, -cap, cap)
            if self.stop_at:
                target = (
                    self.stop_at[2]
                    if self.t - self.stop_at[0] < g("delay", 100) / 1000
                    else 0
                )
            rate = g("accel", 100) if abs(target) > abs(self.drive) else g("brake", 180)
            delta = h * rate / (1 + max(0, g("inertia", 0)) + friction)
        else:
            delta = h * 500 / (1 + friction)
        before = self.v
        self.drive += clamp(target - self.drive, -delta, delta)
        dx = self.drive * h
        if motor:
            pitch = (
                self.r2
                * radians(max(0.01, g("step", 1.8)))
                / (max(1, g("micro", 16)) * gear)
            )
            self.step_fraction += dx / pitch
            n = trunc(self.step_fraction)
            self.step_fraction -= n
            if g("miss", 0):
                n -= (1 if n > 0 else -1) * sum(
                    self.rng.random() < g("miss", 0) for _ in range(abs(n))
                )
            self.steps += n
            dx = pitch * n
            if g("coupled", 0):
                force *= clamp(1 + 3 * (self.r2 / self.r1 - 1), 0.1, 4)
        grip = 1 - clamp(g("slip", 0), 0, 1)
        self.v = (dx / h if motor else self.drive) * grip
        self._move(dx * grip, p)

        # First symmetric mode of a tensioned strip under distributed weight.
        span = max(0.05, g("length", 600) * 0.00072)
        mass = max(0.001, g("gsm", 150) * g("width", 150) * 1e-6)
        force = max(0.05, force + mass * span * abs(self.v - before) / h * 0.001)
        desired = (
            min(0.09 * span, mass * g("gravity", 9.81) * span**2 / (8 * force)) * 1000
        )
        omega = min(60.0, pi / span * sqrt(force / mass))
        self.sag_rate += h * (
            omega**2 * (desired - self.sag) - 0.7 * omega * self.sag_rate
        )
        self.sag += self.sag_rate * h
        self.strain += (force / max(1, g("stiffness", 80)) - self.strain) * (
            1 - exp(-h * 15)
        )

    def _profile(self, p):
        g = p.get
        if not g("gemstone", 0):
            self.temp = None
            self.throttle = 1.0
            self.interval = self.inference = 0.0
            self.timeline.clear()
            self.busy = self.event = None
            self.next_frame = self.ready = self.t
            return
        if self.temp is None:
            self.temp = g("initialTemp", 32)
        self.throttle = 1 + clamp((self.temp - g("threshold", 75)) * 0.045, 0, 2)
        load = g("load", 1)
        self.inference = (
            g("inference", 900)
            * self.throttle
            * (1 + max(0, load - 1) + g("memory", 0))
        )
        self.interval = max(
            g("interval", 1500), g("pre", 35) + self.inference + g("post", 25)
        )

    def _clock(self, p):
        g, t = p.get, self.t
        heat = g("heat", 2.2) * g("load", 1) / self.throttle
        self.temp += self.H * (
            heat - (g("cooling", 0.04) + g("fan", 0)) * (self.temp - g("ambient", 25))
        )
        if t >= self.next_frame:
            self.next_frame += 1 / clamp(g("fps", 28), 1, 120)
            if g("offline", 0) or self.rng.random() < g("drop", 0):
                self.drops += 1
            else:
                transfer = t + (g("transfer", 15) + g("ssh", 0)) / 1000
                self.timeline.append(
                    dict(
                        t=t, x=self.x, lateral=self.lateral, v=self.v, transfer=transfer
                    )
                )
        if self.busy and t >= self.busy["display"]:
            self.event, self.busy = self.busy, None
            self.decisions += 1
        if (
            not self.busy
            and t >= self.ready
            and self.timeline
            and self.timeline[0]["transfer"] <= t
        ):
            item = self.timeline.popleft()
            start = t + g("pre", 35) / 1000
            finish = start + self.inference / 1000
            decision = finish + g("post", 25) / 1000
            self.busy = dict(
                item,
                start=start,
                finish=finish,
                decision=decision,
                display=decision + g("ui", 16) / 1000,
            )
            self.ready = t + self.interval / 1000
        # Bound transferred backlog separately from frames still in transit.
        n = sum(f["transfer"] <= t for f in self.timeline)
        for _ in range(n - max(1, int(g("buffer", 1)))):
            self.timeline.popleft()
            self.drops += 1

    def advance(self, dt, p):
        if self.rng is None:
            self.rng = Random(p.get("seed", 42))
        self.core = max(1, p.get("diameter", 50) / 2)
        self.thickness = max(0.01, p.get("thickness", 0.45))
        self.wrap = max(0, p.get("wrap", 15))
        self._radii()
        self._profile(p)
        if self.pending:
            self._move(self.pending, p)
            self.pending = 0.0
        self.remainder += max(dt, 0)
        while self.remainder >= self.H - 1e-10:
            self.remainder -= self.H
            self.tick += 1
            self.t = self.tick * self.H
            self._profile(p)
            self._drive(p)
            if self.temp is not None:
                self._clock(p)
        return dict(
            x=self.x,
            lateral=self.lateral,
            v=self.v,
            a=self.a,
            b=self.b,
            r1=self.r1,
            r2=self.r2,
            t=self.t,
            sag=self.sag,
            strain=self.strain,
            temp=self.temp,
            throttle=self.throttle,
            interval=self.interval or None,
            inference=self.inference or None,
            drops=self.drops,
            queue=len(self.timeline),
            decisions=self.decisions,
            event=self.event,
            steps=self.steps,
            stopDistance=abs(self.x - self.stop_at[1]) if self.stop_at else None,
            overhang=abs(self.lateral) + p.get("width", 150) / 2
            > p.get("roller", 200) / 2,
        )
