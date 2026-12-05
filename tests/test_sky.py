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


class Snow(unittest.TestCase):
    def test_cover(self):
        from buddy.weather import snow_cover
        c = snow_cover(0, "snow", 2, -3, 0.5)
        self.assertGreater(c, 0)
        self.assertAlmostEqual(snow_cover(c, "cloudy", 1, -5, 2), c, delta=0.05)    # keeps while it freezes
        self.assertLess(snow_cover(c, "clear", 1, 8, 1), c / 2)                      # melts when it's warm
        self.assertLess(snow_cover(c, "rain", 1, 4, 1), snow_cover(c, "cloudy", 1, 4, 1))   # faster in rain

    def test_snowman(self):
        from buddy.weather import snowman_for
        cache = {"cover": 0.8, "cover_since": 0}
        self.assertEqual([snowman_for(cache, m * 60, -2) for m in (5, 25, 55, 100)], [0, 1, 2, 3])
        self.assertEqual(snowman_for({"cover": 0.3, "cover_since": 0}, 7200, 3), 4)            # thawing
        self.assertEqual(snowman_for({"cover": 0.0}, 7200, -2), 0)                             # gone with the snow
