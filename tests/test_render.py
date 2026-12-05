"""Every state, egg and scene renders to a GIF the screen can take. (tools/render_check.py goes further: it
pins every pixel, for refactors.)"""
import io
import unittest

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy.eggs import ALL
from buddy.render.frame import drawing
from buddy.render.gif import render_gif
from buddy.view import apply_outside

BASE = {"headline": "Editing app.py", "detail": "~/projects/x", "model": "Opus 5.5", "project": "x",
        "bars": [("5h", 64, "2h10"), ("7d", 23, "2d4h")], "ctx": 41, "dots": [], "sweaty": True, "prop": "pencil",
        "hat": "santa", "tired": 2, "trail": ["Read", "Edit"], "clock": "14:35", "date": "Thu 03 Dec", "agents": 2,
        "weather": {"icon": "rain", "t": -3, "u": "°"}, "napping": False, "days_left": 3, "ip": "192.168.1.11",
        "limit": "5h", "sky": None}
STATES = ("working", "thinking", "needs_you", "done", "idle", "party", "passed", "comeback", "bug", "tableflip",
          "compacting", "fresh", "limited", "rainstart", "snowstart", "stretch", "friday", "recap",
          "ci_passed", "ci_failed")
STORM = {"kind": "storm", "level": 2, "wind": 2, "temp": "cold", "night": False, "sunny": False, "wet": 0.5}
SCENES = {"yakuza": ("karaoke", "ramen", "smoke", "beach", "street", "disco")}


class Render(unittest.TestCase):
    def gif_ok(self, view, **kw):
        from PIL import Image
        data, frames = render_gif(view, **kw)
        self.assertLess(len(data), 400_000, "too big to upload quickly")
        im = Image.open(io.BytesIO(data))
        self.assertEqual(im.size, (240, 240))
        total = 0                                   # (identical frames in a row are merged in the file)
        for k in range(getattr(im, "n_frames", 1)):
            im.seek(k)
            total += im.info.get("duration", 0)
        self.assertEqual(total, drawing.loop_ms)

    def test_every_state(self):
        for st in STATES:
            for sky in (None, STORM):
                with self.subTest(state=st, sky=bool(sky)):
                    self.gif_ok({**BASE, "state": st, "sky": sky, "thunder": True}, start_ms=777)

    def test_weekly_recap(self):
        r = {"week": True, "sessions": 5, "commits": 99, "time": "17h 56m", "busiest": "Wednesday", "limit": 64}
        self.gif_ok({**BASE, "state": "recap", "recap": r, "sky": None})
        self.gif_ok({**BASE, "state": "recap", "recap": {**r, "busiest": "", "limit": None}, "sky": None})

    def test_moments_dogs_and_seasons(self):
        for st in ("idle", "working", "thinking"):
            for extra in ({"moment": "bird", "dog": "red"}, {"moment": "ufo", "dog": "pied"},
                          {"moment": "star", "dog": "blue", "sky": {**STORM, "kind": "clear", "night": True,
                                                                  "wind": 0}},
                          {"season": "autumn"}, {"season": "spring"}, {"season": "fireflies"},
                          {"heavy": True, "pace": [120, 80]}, {"pile": 3, "dog": "red"}, {"pile": 1},
                          {"weekend": True, "dog": "red"}, {"tree": "presents", "pile": 2}, {"tree": "tree"},
                          {"sky": {**STORM, "kind": "clear", "night": True, "wind": 0, "moon": 9, "glow": ["dusk", 0.4, 2]}},
                          {"sky": {**STORM, "kind": "cloudy", "wind": 0, "cover": 0.6, "snowman": 4, "glow": ["dawn", 0.5, 0]}}):
                with self.subTest(state=st, **{k: str(v)[:20] for k, v in extra.items()}):
                    self.gif_ok({**BASE, "state": st, "sky": None, "clock": "19:05", **extra})

    def test_every_egg_and_scene(self):
        music = {"title": "Song", "artist": "Band", "art": ""}
        for egg in ALL:
            for scene in SCENES.get(egg.key, (None,)):
                for st in ("idle", "working", "done"):
                    with self.subTest(egg=egg.key, scene=scene, state=st):
                        v = {**BASE, "state": st, "eggscene": scene} if scene else {**BASE, "state": st}
                        game = "" if not egg.programs else egg.name
                        self.gif_ok(apply_outside(v, None if game else music, egg.key, game))


if __name__ == "__main__":
    unittest.main()


class EggWeather(unittest.TestCase):
    """Out in the open (the Metro surface, Kamurocho's street, the beach) the weather falls on an easter egg's
    scene; indoors (karaoke, the disco, the cathedral) it stays in the header. (Kino: see KinoSnow.)"""

    def idle(self, egg, scene=None):
        v = {**BASE, "state": "idle", "sky": dict(STORM), "eggscene": scene}
        return apply_outside(v, None, egg, "")

    def test_outdoor_keeps_the_sky(self):
        for egg, scene in (("metro", None), ("yakuza", "beach"), ("yakuza", "smoke"), ("yakuza", "ramen")):
            self.assertTrue(self.idle(egg, scene)["sky"], (egg, scene))

    def test_indoor_drops_it(self):
        for egg, scene in (("yakuza", "karaoke"), ("yakuza", "disco"), ("blasphemous", None)):
            self.assertIsNone(self.idle(egg, scene)["sky"], (egg, scene))

    def test_it_falls_on_the_scene(self):
        wet, dry = self.idle("metro"), self.idle("metro")
        dry["sky"] = None
        self.assertNotEqual(render_gif(wet, correct=False)[0], render_gif(dry, correct=False)[0])


class EggVisitors(unittest.TestCase):
    """Your dog stays with an easter egg through the work, and outdoor scenes get the bird, the UFO and the star."""

    def test_they_render(self):
        for egg, scene in (("metro", None), ("yakuza", "ramen"), ("yakuza", "smoke"), ("yakuza", "beach")):
            for extra in ({"dog": "red", "moment": "bird"}, {"dog": "pied", "moment": "ufo"}, {"moment": "star"}):
                with self.subTest(egg=egg, scene=scene, **extra):
                    v = apply_outside({**BASE, "state": "idle", "eggscene": scene, **extra}, None, egg, "")
                    Render.gif_ok(self, v)


class KinoSnow(unittest.TestCase):
    """Kino's gig: snowing unless it's rain, a storm, hail or a cold fog, and never hot."""

    def test_its_sky(self):
        from buddy.eggs import EGGS
        own = EGGS["kino"].own_sky
        for kind, temp, want in (("clear", "hot", "snow"), ("cloudy", "", "snow"), ("fog", "", "snow"),
                                 ("fog", "cold", "fog"), ("rain", "hot", "rain"), ("storm", "", "storm"),
                                 ("snow", "cold", "snow")):
            sky = own({**STORM, "kind": kind, "temp": temp})
            self.assertEqual(sky["kind"], want, (kind, temp))
            self.assertNotEqual(sky["temp"], "hot")
        self.assertEqual(own(None)["kind"], "snow")

    def test_at_work_too(self):
        v = apply_outside({**BASE, "state": "working", "sky": {**STORM, "kind": "clear", "temp": "hot"}}, None, "kino")
        self.assertEqual(v["sky"]["kind"], "snow")
        v = apply_outside({**BASE, "state": "working", "sky": {**STORM, "kind": "clear"}}, None, "metro")
        self.assertEqual(v["sky"]["kind"], "clear")              # (other eggs keep the real weather at work)


class LimitNapInAnEgg(unittest.TestCase):
    """Napping against a limit's wall during an easter egg: the big clock needs the room, so no egg backdrop."""

    def test_no_backdrop_behind_the_clock(self):
        from unittest import mock
        from buddy.eggs import EGGS
        v = {**BASE, "state": "limited", "napping": True, "clock": "21:22", "egg": "metro", "sky": None}
        with mock.patch.object(type(EGGS["metro"]), "backdrop") as back, \
                mock.patch.object(type(EGGS["metro"]), "overlay") as over:
            render_gif(v, correct=False)
            render_gif({**v, "napping": False, "clock": ""}, correct=False)
        self.assertEqual(back.call_count, over.call_count)
        self.assertTrue(back.called)                         # (only for the one that isn't napping)
        n_first = back.call_count
        with mock.patch.object(type(EGGS["metro"]), "backdrop") as back2:
            render_gif(v, correct=False)
        self.assertFalse(back2.called, n_first)
