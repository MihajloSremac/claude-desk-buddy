"""The things that happen now and then: rare moments, your dogs, the break nudge, the season, the Friday push,
the evening recap. All decided from the clock, so they must be steady between updates."""
import time
import unittest
from unittest import mock

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy.moments import BREAK_EVERY, BREAK_SECS, break_due, dog_visit, rare_moment, season

DAY = 86400
NIGHT = {"kind": "clear", "night": True, "wind": 0}


def local(y, mo, d, h=12, mi=0):
    return time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))


class Rare(unittest.TestCase):
    def test_steady_and_rare(self):
        t0 = local(2026, 12, 4)
        seen = [rare_moment(t, True, NIGHT) for t in range(int(t0), int(t0) + 7 * DAY, 5)]
        self.assertEqual(seen, [rare_moment(t, True, NIGHT) for t in range(int(t0), int(t0) + 7 * DAY, 5)])
        share = sum(1 for m in seen if m) / len(seen)
        self.assertTrue(0.005 < share < 0.05, share)       # about 75 s an hour: rare, but there
        self.assertEqual({m for m in seen if m}, {"bird", "ufo", "star"})
        changes = sum(1 for a, b in zip(seen, seen[1:]) if a != b)
        self.assertLess(changes, 7 * 24 * 2 * 4)            # each one starts and ends once: no flicker

    def test_awake_only_birds_and_no_stars_by_day(self):
        t0 = int(local(2026, 12, 4))
        awake = {rare_moment(t, False) for t in range(t0, t0 + 3 * DAY, 20)}
        self.assertEqual(awake, {"", "bird"})
        day = {rare_moment(t, True, {"kind": "clear", "night": False}) for t in range(t0, t0 + 3 * DAY, 20)}
        self.assertNotIn("star", day)


class Dogs(unittest.TestCase):
    def test_only_your_own_dogs(self):
        t0 = int(local(2026, 12, 4))
        self.assertEqual({dog_visit(t, None) for t in range(t0, t0 + DAY, 600)}, {""})
        self.assertEqual({dog_visit(t, ["poodle"]) for t in range(t0, t0 + DAY, 600)}, {""})
        self.assertEqual({dog_visit(t, "blue") for t in range(t0, t0 + DAY, 600)}, {""})     # not a list: ignored
        pack = {dog_visit(t, ["blue", "pied", "red"]) for t in range(t0, t0 + 3 * DAY, 600)}
        self.assertEqual(pack, {"", "blue", "pied", "red"})


class Breaks(unittest.TestCase):
    def test_every_half_hour_of_nonstop_work(self):
        start = 1_000_000.0
        for worked, due in ((60, 0), (BREAK_EVERY - 1, 0), (BREAK_EVERY + 1, 30), (BREAK_EVERY + BREAK_SECS + 1, 0),
                            (2 * BREAK_EVERY + 5, 60)):
            with self.subTest(worked=worked):
                now = start + worked
                self.assertEqual(break_due({"start": start, "last": now - 10}, now), due)

    def test_not_after_a_rest(self):
        start = 1_000_000.0
        now = start + BREAK_EVERY + 5
        self.assertEqual(break_due({"start": start, "last": now - 20 * 60}, now), 0)
        self.assertEqual(break_due({}, now), 0)


class Seasons(unittest.TestCase):
    def test_by_month(self):
        self.assertEqual(season(local(2026, 10, 20)), "autumn")
        self.assertEqual(season(local(2026, 4, 20)), "spring")
        self.assertEqual(season(local(2026, 1, 20)), "")
        self.assertEqual(season(local(2026, 7, 20, 22)), "fireflies")
        self.assertEqual(season(local(2026, 7, 20, 14)), "")
        self.assertEqual(season(local(2026, 7, 20, 14), {"night": True}), "fireflies")


class FridayPush(unittest.TestCase):
    def reaction(self, when, cmd):
        from buddy.hooks import reaction_for
        with mock.patch("buddy.hooks.time.time", return_value=when):
            return reaction_for({"tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": {}}, False)

    def test_friday_afternoon_push(self):
        fri = local(2026, 12, 4, 17)                   # a Friday
        self.assertEqual(self.reaction(fri, "git push")["kind"], "friday")
        self.assertEqual(self.reaction(fri, "gh pr merge 12")["kind"], "friday")
        self.assertEqual(self.reaction(fri, "git commit -m x")["kind"], "party")       # committing is fine
        self.assertEqual(self.reaction(local(2026, 12, 4, 11), "git push")["kind"], "party")
        self.assertEqual(self.reaction(local(2026, 12, 3, 17), "git push")["kind"], "party")


class Recap(unittest.TestCase):
    NUMS = {"sessions": 3, "tools": 200, "tokens": 1, "commits": 2, "secs": 4 * 3600 + 5 * 60}

    def patched(self, tmp):
        from pathlib import Path
        from buddy import view
        week = {**self.NUMS, "sessions": 9, "commits": 21, "secs": 20 * 3600, "days": {"2026-12-02": 30000,
                                                                                       "2026-12-03": 9000}}
        return (mock.patch.object(view, "RECAP_FILE", Path(tmp) / "recap.json"),
                mock.patch.object(view, "today_numbers", return_value=self.NUMS),
                mock.patch.object(view, "numbers_since", return_value=week))

    def test_once_on_the_first_evening_nap(self):
        import tempfile
        from buddy import view
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = self.patched(tmp)
            with a, b, c:
                self.assertIsNone(view.evening_recap(local(2026, 12, 3, 17), 0))           # too early
                self.assertIsNone(view.evening_recap(local(2026, 12, 3, 19), 3600))        # asleep for an hour already
                t = local(2026, 12, 3, 19, 30)                                            # (a Thursday)
                got = view.evening_recap(t, 0)
                self.assertEqual(got, {"sessions": 3, "tools": 200, "commits": 2, "time": "4h 05m"})
                self.assertEqual(view.evening_recap(t + 60, 60), got)                      # for a minute and a half
                self.assertIsNone(view.evening_recap(t + 120, 120))
                self.assertIsNone(view.evening_recap(t + 3 * 3600, 0))                     # once a day
                self.assertTrue(view.evening_recap(t + DAY, 0))                            # and again tomorrow

    def test_friday_is_the_week(self):
        import tempfile
        from buddy import view
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = self.patched(tmp)
            with a, b, c:
                got = view.evening_recap(local(2026, 12, 4, 19, 30), 0, 64)
        self.assertEqual(got, {"week": True, "sessions": 9, "commits": 21, "time": "20h 00m",
                               "busiest": "Wednesday", "limit": 64})


class Steady(unittest.TestCase):
    def test_no_wall_clock_in_the_drawing(self):
        """The view decides everything: the same view always draws the same picture."""
        from buddy.render.gif import render_gif
        v = {"state": "idle", "headline": "Napping", "detail": "", "model": "Opus", "project": "x",
             "bars": [("5h", 10, "1h"), ("7d", 5, "3d")], "ctx": 10, "dots": [], "sweaty": False, "prop": "",
             "hat": "", "tired": 0, "trail": [], "clock": "19:05", "date": "Fri 04 Dec", "agents": 0,
             "weather": None, "napping": False, "days_left": 0, "limit": "", "sky": None,
             "moment": "bird", "dog": "red", "season": "autumn"}
        self.assertEqual(render_gif(v)[0], render_gif(dict(v))[0])


if __name__ == "__main__":
    unittest.main()


class Christmas(unittest.TestCase):
    def at(self, y, m, d):
        import time as _t
        return _t.mktime((y, m, d, 12, 0, 0, 0, 0, -1))

    def test_orthodox(self):
        from buddy.moments import christmas
        for (m, d), want in (((12, 25), ""), ((12, 31), ""), ((1, 1), "tree"), ((1, 6), "presents"),
                             ((1, 7), "presents"), ((1, 14), "tree"), ((1, 15), "")):
            self.assertEqual(christmas(self.at(2027, m, d), "orthodox"), want, (m, d))

    def test_western_spans_the_new_year(self):
        from buddy.moments import christmas
        for (m, d), want in (((12, 17), ""), ((12, 18), "tree"), ((12, 24), "presents"), ((12, 31), "tree"),
                             ((1, 1), "tree"), ((1, 2), "")):
            self.assertEqual(christmas(self.at(2026 if m == 12 else 2027, m, d), "western"), want, (m, d))
        self.assertEqual(christmas(self.at(2026, 12, 24), False), "")              # turned off
