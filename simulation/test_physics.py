import unittest

if __package__:
    from .physics import Machine
else:
    from physics import Machine


class TransportTests(unittest.TestCase):
    def test_fixed_step(self):
        p = dict(mode="human", gemstone=1, drop=0.2)
        expected = Machine().advance(12, p)
        m = Machine()
        for _ in range(360):
            actual = m.advance(1 / 30, p)
        self.assertEqual(expected, actual)

    def test_roll_and_reverse(self):
        m = Machine()
        m.drag(100, 6)
        s = m.advance(0, {})
        self.assertAlmostEqual(s["r1"] ** 2 + s["r2"] ** 2, 40**2 + 25**2)
        self.assertAlmostEqual(s["b"] * (25 + s["r2"]) / 2, 100)
        self.assertAlmostEqual(s["a"] * (40 + s["r1"]) / 2, 100)
        m.drag(-100, -6)
        s = m.advance(0, {})
        for key in ("a", "b", "x", "lateral"):
            self.assertAlmostEqual(s[key], 0.0)

    def test_manual(self):
        self.assertEqual(Machine().advance(1, {})["x"], 0)
        self.assertAlmostEqual(
            Machine().advance(10, dict(direction=1))["x"], 100, delta=0.1
        )
        self.assertTrue(Machine().advance(1, dict(width=300))["overhang"])

    def test_tension(self):
        loose = Machine().advance(2, dict(tension=0.5))
        taut = Machine().advance(2, dict(tension=2))
        self.assertGreater(loose["sag"], taut["sag"])
        self.assertLess(loose["strain"], taut["strain"])

    def test_gemstone(self):
        s = Machine().advance(5, dict(gemstone=1))
        self.assertEqual(s["decisions"], 3)
        e = s["event"]
        ts = [e[k] for k in ("t", "transfer", "start", "finish", "decision", "display")]
        self.assertEqual(ts, sorted(ts))
        self.assertAlmostEqual(e["finish"] - e["start"], 0.9)
        self.assertGreater(s["drops"], 0)
        self.assertIsNone(Machine().advance(2, {})["temp"])

    def test_connection(self):
        m = Machine()
        s = m.advance(3, dict(gemstone=1, offline=1))
        self.assertEqual(s["decisions"], 0)
        self.assertGreater(s["drops"], 70)
        self.assertEqual(m.advance(1.1, dict(gemstone=1))["decisions"], 1)

    def test_thermal(self):
        hot = Machine().advance(120, dict(gemstone=1, load=2))
        cool = Machine().advance(120, dict(gemstone=1, load=2, fan=0.2))
        self.assertGreater(hot["temp"], cool["temp"])
        self.assertGreater(hot["interval"], cool["interval"])
        self.assertGreater(cool["decisions"], hot["decisions"])

    def test_braking(self):
        p = dict(mode="motor", direction=1, speed=3)
        m = Machine()
        m.advance(1, p)
        m.stop()
        s = m.advance(1, p)
        self.assertEqual(s["v"], 0)
        self.assertAlmostEqual(s["stopDistance"], 3 + 30**2 * 1.05 / 360, delta=0.5)
        m.resume()
        self.assertGreater(m.advance(1, p)["v"], 0)

    def test_steps(self):
        p = dict(mode="motor", direction=1, speed=10, gemstone=1)
        stalled = Machine().advance(1, dict(p, miss=1))
        self.assertEqual(stalled["x"], 0)
        self.assertEqual(stalled["v"], 0)
        self.assertAlmostEqual(
            Machine().advance(1, dict(direction=1, slip=0.25))["v"], 7.5
        )
        adaptive = Machine().advance(1, dict(p, adaptive=1))
        self.assertLess(adaptive["v"], Machine().advance(1, p)["v"])
        self.assertGreater(adaptive["steps"], 0)
