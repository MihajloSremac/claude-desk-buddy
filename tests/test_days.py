"""The crowded corner beside the nap, New Year's fireworks and Easter."""
import time
import unittest

import helpers
assert helpers.ROOT.exists()
from buddy.daemon import wanted_brightness
from buddy.moments import easter, new_year, orthodox_easter, western_easter
from buddy.render.gif import render_gif
from buddy.render.scenery import nap_corner
from buddy.view import occasion
from test_render import BASE

at = lambda *ymdhm: time.mktime(tuple(ymdhm) + (0, 0, 0, -1))
SNOWMAN = {"kind": "cloudy", "level": 1, "wind": 0, "temp": "cold", "night": False, "sunny": False, "wet": 0,
           "cover": 1.0, "snowman": 3}


class Corner(unittest.TestCase):
    def nap(self, **kw):
        return {**BASE, "state": "idle", "clock": "10:00", "limit": "", "egg": "", "music": None, **kw}

    def test_one_thing_by_priority(self):
        full = self.nap(easter=True, pile=2, tree="tree", dog="red", sky=SNOWMAN)
        self.assertEqual(nap_corner(full), "easter")
        self.assertEqual(nap_corner({**full, "easter": None}), "pile")
        self.assertEqual(nap_corner({**full, "easter": None, "pile": None}), "tree")
        self.assertEqual(nap_corner(self.nap(dog="red", sky=SNOWMAN)), "snowman")
        self.assertEqual(nap_corner(self.nap(dog="red", sky=None)), "dog")

    def test_nobody_by_the_wall(self):
        self.assertEqual(nap_corner(self.nap(tree="tree", limit="5h", state="limited", napping=True)), "")

    def test_listening_only_the_snowman(self):
        song = {"title": "a", "artist": "b", "art": ""}
        self.assertEqual(nap_corner(self.nap(tree="tree", music=song, sky=SNOWMAN)), "snowman")
        self.assertEqual(nap_corner(self.nap(tree="tree", music=song, sky=None)), "")

    def test_crowded_naps_draw(self):
        for kw in ({"tree": "presents", "dog": "red", "sky": SNOWMAN, "weekend": True}, {"pile": 3, "dog": "pied"},
                   {"easter": True, "dog": "blue"}):
            with self.subTest(**{k: str(v)[:12] for k, v in kw.items()}):
                render_gif(self.nap(**kw), correct=False)


class NewYear(unittest.TestCase):
    def test_the_first_half_hour(self):
        self.assertEqual(new_year(at(2027, 1, 1, 0, 0)), "western")
        self.assertEqual(new_year(at(2027, 1, 1, 0, 29)), "western")
        self.assertEqual(new_year(at(2027, 1, 1, 0, 30)), "")
        self.assertEqual(new_year(at(2026, 12, 31, 23, 59)), "")
        self.assertEqual(new_year(at(2027, 1, 14, 0, 5)), "")
        self.assertEqual(new_year(at(2027, 1, 14, 0, 5), "orthodox"), "orthodox")
        self.assertEqual(new_year(at(2027, 1, 1, 0, 5), "orthodox"), "western")       # (both, in Serbia)

    def test_party_hat_for_the_orthodox_one_too(self):
        self.assertEqual(occasion(at(2027, 1, 13, 20, 0), "", "orthodox"), "newyear")
        self.assertEqual(occasion(at(2027, 1, 13, 20, 0), "", "western"), "")

    def test_the_screen_stays_lit(self):
        view = {"state": "idle", "fireworks": "western"}
        self.assertEqual(wanted_brightness(40, {"napping_for": 3600, "uptime": 9e9}, view, at(2027, 1, 1, 0, 10)), 40)
        self.assertEqual(wanted_brightness(40, {"napping_for": 3600, "uptime": 9e9}, {"state": "idle"},
                                           at(2027, 1, 1, 0, 10)), 0)

    def test_fireworks_draw_and_stay_small(self):
        night = {"kind": "clear", "level": 1, "wind": 0, "temp": "", "night": True, "sunny": False, "wet": 0}
        data, frames = render_gif({**BASE, "state": "idle", "clock": "00:04", "fireworks": "western", "sky": night,
                                   "egg": "", "music": None, "limit": ""}, correct=False)
        self.assertEqual(len(frames), 96)
        self.assertLess(len(data), 200_000)


class Easter(unittest.TestCase):
    def test_the_dates(self):
        self.assertEqual([orthodox_easter(y) for y in (2025, 2026, 2027, 2028, 2030)],
                         [(4, 20), (4, 12), (5, 2), (4, 16), (4, 28)])
        self.assertEqual([western_easter(y) for y in (2025, 2026, 2027, 2028, 2030)],
                         [(4, 20), (4, 5), (3, 28), (4, 16), (4, 21)])

    def test_good_friday_to_easter_monday(self):
        self.assertEqual([easter(at(2027, 4, d, 10, 0), "orthodox") for d in (29, 30)] +
                         [easter(at(2027, 5, d, 10, 0), "orthodox") for d in (1, 2, 3, 4)], [None, -2, -1, 0, 1, None])
        self.assertEqual(easter(at(2027, 3, 28, 10, 0), "western"), 0)
        self.assertIsNone(easter(at(2027, 3, 28, 10, 0), "orthodox"))


if __name__ == "__main__":
    unittest.main()
