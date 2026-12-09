#!/usr/bin/env python3
"""Regenerate the images in docs/ from the real renderer:  python3 tools/make_docs.py"""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from buddy import config  # noqa: E402
from buddy.render import canvas, header  # noqa: E402
from buddy.render.frame import drawing  # noqa: E402
from buddy.render.gif import render_gif  # noqa: E402
from buddy.render.scenes import scene_frames  # noqa: E402
from buddy.view import apply_outside  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = ROOT / "docs"
SCALE = 2                       # pixel art stays crisp on high-density displays
CARD = (27, 27, 26)
LABEL = (236, 232, 220)
MUTED = (150, 147, 138)

SAMPLE = {"model": "Opus 5.5", "project": "desk-buddy", "bars": [("5h", 64, "2h10"), ("7d", 23, "2d4h")],
          "ctx": 48, "dots": [("busy", True), ("you", False), ("idle", False)], "sweaty": False, "prop": "",
          "hat": "", "tired": 0, "trail": [], "clock": "", "date": "", "agents": 0, "weather": None, "sky": None}
TRAIL = ["Read", "Grep", "Edit"]


def sky(kind, level=1, **kw):
    return {"kind": kind, "level": level, "wind": 0, "temp": "", "night": False, "sunny": kind == "clear",
            "wet": 0, **kw}


def nap(icon, t, **kw):
    return {"clock": "14:35", "date": "Thu 03 Dec", "weather": {"icon": icon, "t": t, "u": "°"}, **kw}

STATES = [  # file, state, headline, detail, prop, extra view fields
    ("working", "working", "Editing app.py", "~/projects/desk-buddy", "pencil", {"trail": TRAIL}),
    ("needs-you", "needs_you", "Needs your approval", "waiting 4m · Bash: git push", "", {}),
    ("thinking", "thinking", "Thinking…", "", "", {}),
    ("done", "done", "Done in 6m 12s", "Fixed the date parser", "", {}),
    ("party", "party", "Committed!", "git commit -m 'Add mascot'", "", {}),
    ("passed", "passed", "Tests passed!", "pytest -q", "", {}),
    ("bug", "bug", "Oops, that failed", "npm test", "", {}),
    ("tableflip", "tableflip", "3 fails in a row!", "npm run build", "", {}),
    ("comeback", "comeback", "Finally, tests pass!", "npm test", "", {}),
    ("helpers", "working", "Delegating to an agent", "running 2m · Explore the codebase", "magnifier",
     {"agents": 3, "trail": ["Agent", "Read", "Grep"]}),
    ("compacting", "compacting", "Tidying up memory…", "compacting the conversation", "", {}),
    ("late", "working", "Editing app.py", "~/projects/desk-buddy", "coffee", {"trail": TRAIL}),
    ("limit-5h", "limited", "5-hour limit reached", "back at 15:40 · in 1h20", "", {"limit": "5h"}),
    ("limit-week", "limited", "Weekly limit reached", "back Tue 09:00 · in 3d", "", {"limit": "7d", "days_left": 3}),
    ("napping-limit", "limited", "5-hour limit reached", "back at 15:40 · in 1h20", "",
     {"limit": "5h", "napping": True, "clock": "14:35", "date": "Thu 03 Dec", "weather": {"icon": "cloud", "t": -4, "u": "°"}}),
    ("napping", "idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     {"clock": "14:35", "date": "Thu 03 Dec", "weather": {"icon": "partly", "t": 7, "u": "°"}}),
    ("tired", "working", "Editing app.py", "~/projects/desk-buddy", "pencil", {"tired": 2, "trail": TRAIL}),
    ("fresh", "fresh", "Fresh limits!", "5h window reset", "", {}),
    # weather (README "Weather" section)
    ("wx-rainstart", "rainstart", "It's raining!", "in Belgrade", "", {"sky": sky("rain", 1)}),
    ("wx-drizzle", "working", "Editing app.py", "~/projects/desk-buddy", "pencil", {"sky": sky("rain", 1)}),
    ("wx-downpour", "working", "Running a command", "npm run build", "terminal", {"sky": sky("rain", 3, wet=1.0)}),
    ("wx-storm", "working", "Running a command", "npm test", "terminal", {"sky": sky("storm", 3, wind=1, wet=0.8), "thunder": True}),
    ("wx-rain-nap", "idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     nap("rain", 9, sky=sky("rain", 2, wet=0.7))),
    ("wx-snowstart", "snowstart", "It's snowing!", "in Belgrade", "", {"hat": "santa", "sky": sky("snow", 1, temp="cold")}),
    ("wx-snow", "idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     nap("snow", -2, hat="santa", sky=sky("snow", 2, temp="cold"))),
    ("wx-hail", "done", "Done in 2m 40s", "Fixed the date parser", "", {"sky": sky("hail", 2)}),
    ("wx-freezing", "idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     nap("rain", -1, sky=sky("freezing", 1, temp="cold"))),
    ("wx-fog", "thinking", "Thinking…", "", "", {"sky": sky("fog", 2)}),
    ("wx-wind", "working", "Searching the web", "weather in Belgrade", "globe", {"sky": sky("cloudy", wind=1)}),
    ("wx-kosava", "working", "Editing app.py", "~/projects/desk-buddy", "pencil", {"hat": "santa", "sky": sky("cloudy", wind=2)}),
    ("wx-cold", "working", "Editing app.py", "~/projects/desk-buddy", "pencil",
     {"sky": sky("cloudy", temp="cold"), "tired": 2, "trail": TRAIL}),
    ("wx-hot", "working", "Editing app.py", "~/projects/desk-buddy", "pencil",
     {"sky": sky("clear", temp="hot", sunny=True), "sweaty": True}),
    ("wx-stars", "idle", "Napping since 19:40", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("moon", 4, sky=sky("clear", night=True, sunny=False, moon=10)), "clock": "21:30"}),
    ("christmas", "idle", "Napping since 18:10", "Today: 2 sessions · 96 tools · 41k tok", "",
     {**nap("snow", -3, sky=sky("snow", 1, temp="cold", night=True, sunny=False)), "clock": "19:07",
      "tree": "presents"}),
    ("wx-snowman", "idle", "Napping since 15:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("cloud", -4, sky=sky("cloudy", temp="cold", cover=0.8, snowman=3)), "clock": "16:05"}),
    ("fireworks", "idle", "Happy New Year!", "Welcome, 2027", "",
     {**nap("moon", -2, sky=sky("clear", night=True, sunny=False, temp="cold", moon=20)), "clock": "00:04",
      "date": "Fri 01 Jan", "hat": "newyear", "fireworks": "western"}),
    ("easter", "idle", "Hristos vaskrse!", "Vaistinu vaskrse!", "",
     {**nap("sun", 17, sky=sky("clear")), "clock": "10:40", "date": "Sun 02 May", "easter": True, "dog": "red"}),
    ("weekend", "idle", "Napping since 08:40", "Today: 1 session · 12 tools · 6k tok", "",
     {**nap("sun", 4, sky=sky("clear")), "clock": "09:12", "date": "Sat 05 Dec", "weekend": True, "dog": "blue"}),
    ("wx-dusk", "idle", "Napping since 15:50", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("sun", 6, sky=sky("clear", glow=["dusk", 0.9, -1])), "clock": "16:12"}),
    ("wx-dusk-cloudy", "idle", "Napping since 15:50", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("cloud", 6, sky=sky("cloudy", glow=["dusk", 0.5, 0])), "clock": "16:20"}),
    ("wx-dawn", "idle", "Napping since 06:10", "Today: 1 session · 4 tools · 2k tok", "",
     {**nap("sun", -2, sky=sky("clear", glow=["dawn", 0.8, 1], temp="cold")), "clock": "07:24"}),
    # heads-ups (README "Heads-up" section)
    ("ci-passed", "ci_passed", "CI passed!", "4 checks · you/desk-buddy", "", {}),
    ("ci-failed", "ci_failed", "CI failed", "test (ubuntu) · you/desk-buddy", "", {}),
    ("backpack", "working", "Editing app.py", "~/projects/desk-buddy", "pencil",
     {"trail": TRAIL, "ctx": 91, "heavy": True, "pace": [None, 118]}),
    ("pile-work", "working", "Editing app.py", "~/projects/desk-buddy", "pencil", {"trail": TRAIL, "pile": 3}),
    # now and then (README "Now and then" section)
    ("friday", "friday", "Pushed on a Friday?!", "git push origin main", "", {}),
    ("break", "stretch", "Time for a break", "30 min of work · stretch, sip water", "", {}),
    ("recap", "recap", "That's a wrap!", "Here's your day", "",
     {"recap": {"sessions": 4, "tools": 212, "commits": 3, "time": "5h 20m"}}),
    ("recap-week", "recap", "That's a wrap!", "Here's your week", "",
     {"recap": {"week": True, "sessions": 14, "commits": 37, "time": "21h 40m", "busiest": "Wednesday", "limit": 64}}),
    ("moment-bird", "working", "Editing app.py", "~/projects/desk-buddy", "pencil",
     {"trail": TRAIL, "moment": "bird", "dog": "red"}),
    ("dog-think", "thinking", "Thinking…", "", "", {"dog": "blue"}),
    ("moment-star", "idle", "Napping since 21:10", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("moon", 4, sky=sky("clear", night=True, sunny=False)), "clock": "21:30", "moment": "star"}),
    ("season-autumn", "idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("partly", 11), "date": "Tue 20 Oct", "season": "autumn"}),
    ("season-spring", "idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("partly", 17), "date": "Mon 20 Apr", "season": "spring"}),
    ("season-fireflies", "idle", "Napping since 21:10", "Today: 3 sessions · 212 tools · 96k tok", "",
     {**nap("moon", 22, sky=sky("clear", night=True, sunny=False)), "clock": "21:40", "date": "Mon 20 Jul",
      "season": "fireflies"}),
]


def view(state, headline, detail, prop="", **extra):
    return {**SAMPLE, "state": state, "headline": headline, "detail": detail, "prop": prop, **extra}


def scaled_gif(v, path, keep=None):
    """Record the real renderer at 2x. keep = (first, last) frame to cut a short clip out of the loop."""
    data, _ = render_gif(v, correct=False)
    flash = drawing.flash                          # a thunderclap: its frame's colours go in the palette too
    src = Image.open(io.BytesIO(data))
    frames, durs = [], []
    try:
        while True:
            frames.append(src.convert("RGB").resize((config.W * SCALE, config.H * SCALE), Image.NEAREST))
            durs.append(src.info.get("duration", 100))
            src.seek(src.tell() + 1)
    except EOFError:
        pass
    first = keep[0] if keep else 0
    if keep:
        frames, durs = frames[keep[0]:keep[1]], durs[keep[0]:keep[1]]
    sheet = frames[0]
    if flash is not None and 0 <= flash - first < len(frames):
        sheet = Image.new("RGB", (frames[0].width * 2, frames[0].height))
        sheet.paste(frames[0], (0, 0))
        sheet.paste(frames[flash - first], (frames[0].width, 0))
    pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=False, disposal=1)
    return frames


def still(v, frame=1 / 3):
    _, frames = render_gif(v, correct=False)
    return frames[int(len(frames) * frame)]


def font(size, bold=False):
    return ImageFont.truetype(str(config.FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def anatomy():
    """The screen at 2x with callouts explaining each part."""
    scr = still(view("working", "Editing app.py", "~/projects/desk-buddy", "pencil", trail=TRAIL)).resize((480, 480), Image.NEAREST)
    W, H = 1040, 560
    im = Image.new("RGB", (W, H), CARD)
    d = ImageDraw.Draw(im)
    sx, sy = 40, 40
    d.rounded_rectangle([sx - 14, sy - 14, sx + 494, sy + 494], 22, fill=(214, 150, 40))   # the orange case
    im.paste(scr, (sx, sy))
    notes = [  # y on the screen (in 240px units), title, text
        (13, "Model and sessions", "A dot per open session; orange = needs you"),
        (27, "Context window", "Thin strip, fills as the conversation grows"),
        (75, "The mascot", "Shows what Claude is doing right now"),
        (126, "Activity", "The tool and file, or what it's waiting for"),
        (161, "Recent tools", "The last few tools Claude used, newest brightest"),
        (177, "5-hour limit", "Usage and time until it resets"),
        (211, "7-day limit", "Yellow from 50%, red from 80%"),
    ]
    tx = 600
    for i, (y, title, text) in enumerate(notes):
        py = sy + y * 2
        ty = 40 + i * 70
        d.line([(sx + 488, py), (tx - 30, ty + 12)], fill=MUTED, width=2)
        d.ellipse([sx + 482, py - 6, sx + 494, py + 6], fill=LABEL)
        d.text((tx - 20, ty), title, fill=LABEL, font=font(22, True))
        d.text((tx - 20, ty + 30), text, fill=MUTED, font=font(17))
    im.save(OUT / "anatomy.png", optimize=True)


def props():
    """The mascot with each prop, cropped from real frames."""
    tiles = []
    for prop, label in (("pencil", "editing"), ("terminal", "commands"), ("magnifier", "reading"),
                        ("globe", "web"), ("wrench", "other tools"), ("buddy", "sub-agents")):
        fr = still(view("working", "", "", prop), frame=0.12 if prop != "buddy" else 0.52)
        tiles.append((fr.crop((0, canvas.SCENE_Y + 8, config.W, canvas.GROUND + 4)), label))
    tile_sheet(tiles, OUT / "props.png")


def hats():
    """Seasonal hats and the tired look, cropped from real frames."""
    tiles = []
    for hat, label in (("santa", "December"), ("newyear", "New Year"), ("birthday", "your birthday"),
                       ("pumpkin", "Halloween")):
        fr = still(view("done", "", "", hat=hat), frame=0.6)
        tiles.append((fr.crop((40, canvas.SCENE_Y, config.W - 40, canvas.GROUND + 4)), label))
    fr = still(view("thinking", "", "", tired=2), frame=0.68)            # mid-yawn
    tiles.append((fr.crop((40, canvas.SCENE_Y, config.W - 40, canvas.GROUND + 4)), "3 hours without a break"))
    fr = still(view("thinking", "", "", tired=2), frame=0.1)             # bags under the eyes
    tiles.append((fr.crop((40, canvas.SCENE_Y, config.W - 40, canvas.GROUND + 4)), "tired eyes"))
    tile_sheet(tiles, OUT / "hats.png")


def tile_sheet(tiles, path):
    tw, th = tiles[0][0].size
    pad = 20
    im = Image.new("RGB", (3 * tw * SCALE // 2 + 4 * pad, 2 * (th * SCALE // 2 + 40) + pad), CARD)
    d = ImageDraw.Draw(im)
    for i, (t, label) in enumerate(tiles):
        t = t.resize((tw * SCALE // 2, th * SCALE // 2), Image.NEAREST)
        x = pad + (i % 3) * (t.width + pad)
        y = pad + (i // 3) * (t.height + 40)
        im.paste(t, (x, y))
        d.text((x + t.width // 2, y + t.height + 16), label, fill=MUTED, font=font(16), anchor="mm")
    im.save(path, optimize=True)


def thunder_clips():
    """Close-ups of the thunderclap fright, walking and napping: a few frames either side of the flash."""
    storm = sky("storm", 3, wind=1, wet=0.8)
    for name, v in (("wx-thunder-walk", view("working", "Running a command", "npm test", "terminal", sky=storm, thunder=True)),
                    ("wx-thunder-nap", view("idle", "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok",
                                            **nap("storm", 12, sky=storm), thunder=True))):
        n = len(scene_frames(v))
        flash = n * 5 // 8
        scaled_gif(v, OUT / f"{name}.gif", keep=(flash - 8, flash + 14))


def moment_clips():
    """The napping moments are a few seconds of a minute-long loop: cut those seconds out."""
    napping = "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok"
    for name, extra, (t0, t1) in (("moment-ufo", {"moment": "ufo"}, (0.13, 0.42)),
                                  ("moment-bird-nap", {"moment": "bird", "dog": "pied"}, (0.06, 0.6)),
                                  ("dog-nap", {"dog": "pied"}, (0.18, 0.34))):
        v = view("idle", *napping, **nap("partly", 9), **extra)
        v["dots"] = []
        n = len(scene_frames(v))
        scaled_gif(v, OUT / f"{name}.gif", keep=(int(n * t0), int(n * t1)))
    v = view("idle", "Napping since 14:20", "CI running 3m · you/desk-buddy", **nap("partly", 9))
    scaled_gif(v, OUT / "ci-watch.gif", keep=(0, 40))         # (the napping line is the point here)
    v = view("idle", "Napping since 14:20", "3 commits not pushed · 2h40", **nap("partly", 9), pile=2)
    scaled_gif(v, OUT / "pile.gif", keep=(0, 40))


def made_up_cover():
    """A cover drawn here (no real album art in the repo): a sun setting over the sea."""
    import tempfile
    im = Image.new("RGB", (120, 120), (40, 30, 90))
    d = ImageDraw.Draw(im)
    for y in range(0, 70, 10):
        d.rectangle([0, y, 120, y + 9], fill=(60 + y * 2, 30 + y, 110 - y))
    d.ellipse([30, 35, 90, 95], fill=(250, 150, 40))
    d.rectangle([0, 72, 120, 120], fill=(30, 90, 170))
    for y in range(78, 120, 9):
        d.rectangle([40 - (y - 78) // 3, y, 80 + (y - 78) // 3, y + 2], fill=(250, 180, 80))
    path = Path(tempfile.gettempdir()) / "desk-buddy-cover.png"
    im.save(path)
    return path


def outside_demos():
    """Music and the game / band easter eggs."""
    cover = str(made_up_cover())
    song = {"title": "Midnight Tunnels", "artist": "The Pixel Band", "art": "demo", "art_path": cover}
    kino = {"title": "Группа крови", "artist": "Kino", "art": "demo", "art_path": cover}
    karaoke = {"title": "Baka Mitai", "artist": "Takaya Kuroda", "art": "demo", "art_path": cover}
    napping = "Napping since 14:20", "Today: 3 sessions · 212 tools · 96k tok"
    for name, v, music, egg, game in (
            ("music-nap", view("idle", *napping, **nap("cloud", 12)), song, "", ""),
            ("music-work", view("working", "Running a command", "npm test", "terminal"), song, "", ""),
            ("egg-metro", view("idle", *napping, **nap("rain", 7, sky=sky("rain", 2, wet=0.7)), dog="blue"), None, "metro",
             "Metro Exodus"),
            ("egg-metro-work", view("working", "Editing app.py", "~/projects/desk-buddy", "pencil", hat="santa"),
             None, "metro", "Metro Exodus"),
            ("egg-blasphemous", view("idle", *napping, **nap("cloud", 12)), None, "blasphemous", "Blasphemous"),
            ("egg-blasphemous-work", view("working", "Editing app.py", "~/projects/desk-buddy", "pencil", hat="santa"),
             None, "blasphemous", "Blasphemous"),
            ("egg-yakuza", view("idle", *napping, **nap("moon", 9), eggscene="karaoke"), karaoke, "yakuza", ""),
            ("egg-yakuza-ramen", view("idle", *napping, **nap("rain", 7, sky=sky("rain", 2, wet=0.7)), eggscene="ramen"),
             None, "yakuza", "Yakuza 0"),
            ("egg-yakuza-smoke", view("idle", *napping, **nap("moon", 9), eggscene="smoke", moment="ufo"), None, "yakuza",
             "Yakuza 0"),
            ("egg-yakuza-beach", view("idle", *napping, **nap("moon", 18), eggscene="beach", dog="red"), None, "yakuza",
             "Yakuza 3"),
            ("egg-yakuza-beach-work", view("working", "Running a command", "npm test", "terminal", eggscene="beach"),
             None, "yakuza", "Yakuza 3"),
            ("egg-yakuza-disco", view("idle", *napping, **nap("moon", 9), eggscene="disco"), None, "yakuza", "Yakuza 0"),
            ("egg-yakuza-disco-work", view("working", "Editing app.py", "~/projects/desk-buddy", "pencil",
                                           eggscene="disco"), None, "yakuza", "Yakuza 0"),
            ("egg-yakuza-work", view("working", "Editing app.py", "~/projects/desk-buddy", "pencil", hat="santa",
                                     eggscene="ramen"), None, "yakuza", "Yakuza 0"),
            ("egg-expedition33", view("idle", *napping, **nap("partly", 9), eggscene="camp", dog="red"), None,
             "expedition33", "Expedition 33"),
            ("egg-expedition33-esquie", view("idle", *napping, **nap("partly", 9), eggscene="esquie"), None,
             "expedition33", "Expedition 33"),
            ("egg-expedition33-work", view("working", "Editing app.py", "~/projects/desk-buddy", "pencil"), None,
             "expedition33", "Expedition 33"),
            ("egg-kino", view("idle", *napping, **nap("snow", -2)), kino, "kino", ""),
            ("egg-kino-work", view("working", "Running a command", "npm test", "terminal",
                                   sky=sky("snow", 1, temp="cold")), kino, "kino", "")):
        header._art.clear()
        if v["state"] == "idle":
            v["dots"] = []                                  # napping: usually just the one session open
        scaled_gif(apply_outside(v, music, egg, game), OUT / f"{name}.gif")


REEL = (("hero", 0, 2400), ("needs-you", 0, 1600), ("party", 0, 2000), ("wx-thunder-walk", 0, 2600),
        ("wx-snow", 0, 2400), ("wx-rain-nap", 0, 2400), ("limit-5h", 0, 2600), ("egg-metro", 0.2, 2800),
        ("egg-blasphemous", 0.1, 2800), ("egg-kino", 0.1, 2600), ("egg-yakuza", 0.45, 2600),
        ("egg-yakuza-smoke", 0.1, 2400), ("egg-yakuza-disco", 0, 2880), ("egg-yakuza-beach", 0.18, 3400), ("egg-expedition33-esquie", 0.25, 2600),
        ("moment-bird", 0, 2600),
        ("moment-ufo", 0.3, 2600))


def reel():
    """The README's showreel: the best moments, cut from the GIFs above (so it is the real renderer too)."""
    frames, durs = [], []
    for name, start, want in REEL:
        src = Image.open(OUT / f"{name}.gif")
        clip = []
        try:
            while True:
                clip.append((src.convert("RGB"), src.info.get("duration", 100)))
                src.seek(src.tell() + 1)
        except EOFError:
            pass
        k, got = int(len(clip) * start), 0
        while got < want:
            f, dur = clip[k % len(clip)]
            frames.append(f); durs.append(dur)
            got += dur; k += 1
    q = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    q[0].save(OUT / "reel.gif", save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=False, disposal=1)



def main():
    OUT.mkdir(exist_ok=True)
    for f in ("preview.gif", "states.png"):
        (OUT / f).unlink(missing_ok=True)
    scaled_gif(view("working", "Editing app.py", "~/projects/desk-buddy", "pencil", trail=TRAIL), OUT / "hero.gif")
    for name, state, head, det, prop, extra in STATES:
        scaled_gif(view(state, head, det, prop, **extra), OUT / f"{name}.gif")
    anatomy()
    props()
    hats()
    thunder_clips()
    moment_clips()
    outside_demos()
    reel()
    for p in sorted(OUT.iterdir()):
        print(f"{p.name:16} {p.stat().st_size // 1024:4d} KB")


if __name__ == "__main__":
    main()
