"""The sky's own clockwork: the moon's phase, and dawn / dusk around the real sunrise and sunset."""
import calendar
import unittest

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy.weather import glow_for, moon_phase


def utc(s):
    return calendar.timegm(__import__("time").strptime(s, "%Y-%m-%d %H:%M"))


class Moon(unittest.TestCase):
    def test_known_moons(self):
        for when, phase in (("2024-01-11 11:57", 0), ("2024-01-25 17:54", 14), ("2025-03-14 06:55", 14),
                            ("2025-09-21 19:54", 0), ("2026-01-03 10:03", 14)):
            got = moon_phase(utc(when))
            self.assertLessEqual(min(abs(got - phase), 28 - abs(got - phase)), 1, when)


class Glow(unittest.TestCase):
    SUN = {"sun": [("rise", 10_000), ("set", 50_000)]}

    def test_around_sunset(self):
        self.assertEqual(glow_for(self.SUN, 50_000, "clear", 1)[:2], ["dusk", 1.0])
        self.assertEqual(glow_for(self.SUN, 10_000 - 600, "clear", 1)[0], "dawn")
        self.assertIsNone(glow_for(self.SUN, 30_000, "clear", 1))              # midday: nothing

    def test_the_weather_decides(self):
        clear, cloudy, fog = (glow_for(self.SUN, 50_000, k, 1)[1] for k in ("clear", "cloudy", "fog"))
        self.assertGreater(clear, cloudy)
        self.assertGreater(cloudy, fog)
        for kind, level in (("rain", 2), ("snow", 1), ("storm", 3), ("hail", 2)):
            self.assertIsNone(glow_for(self.SUN, 50_000, kind, level), kind)   # not through proper weather
        self.assertIsNone(glow_for({}, 50_000, "clear", 1))                     # (no sunrise / sunset known yet)


class Pulse(unittest.TestCase):
    def test_brighter_than_normal(self):
        from buddy.daemon import pulse_level
        for normal in (1, 18, 50, 120, 255):
            hi = pulse_level(normal)
            self.assertLessEqual(hi, 255)
            self.assertTrue(hi > normal or normal == 255, normal)
            self.assertGreaterEqual(hi - normal, min(60, 255 - normal))     # (a visible jump, even when dim)
