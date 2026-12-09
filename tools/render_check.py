#!/usr/bin/env python3
"""Render a fixed, wide set of views and compare checksums of the GIFs, to prove a refactor changes nothing
on screen.

    python3 tools/render_check.py save      record the checksums (tools/render_check.json)
    python3 tools/render_check.py check     render again and list every view whose GIF changed

Run `save` before a refactor and `check` after each step. A change you made on purpose (new art) shows up
here too: look at it, then `save` again.
"""
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent / "render_check.json"


def api():
    """The renderer's entry points, wherever they live."""
    from buddy.render.gif import render_gif
    from buddy.view import apply_outside
    try:
        from buddy.eggs import EGG_NAMES
    except ImportError:                                 # before the easter-egg registry
        from buddy.outside import EGG_NAMES
    return render_gif, apply_outside, EGG_NAMES


BASE = {"headline": "Editing app.py", "detail": "~/projects/desk-buddy", "model": "Opus 5.5", "project": "desk-buddy",
        "bars": [("5h", 64, "2h10"), ("7d", 23, "2d4h")], "ctx": 41, "dots": [("you", True), ("busy", False)], "sweaty": False,
        "prop": "pencil", "hat": "", "tired": 0, "trail": ["Read", "Grep", "Edit"], "clock": "14:35",
        "date": "Thu 03 Dec", "agents": 0, "weather": {"icon": "rain", "t": 7, "u": "°"}, "napping": False,
        "days_left": 0, "ip": "192.168.1.11", "limit": "", "sky": None}

SKIES = {
    "clear": None,
    "rain": {"kind": "rain", "level": 2, "wind": 1, "temp": "", "night": False, "sunny": False, "wet": 0.7},
    "snow": {"kind": "snow", "level": 2, "wind": 0, "temp": "cold", "night": False, "sunny": False, "wet": 0.0},
    "storm": {"kind": "storm", "level": 3, "wind": 2, "temp": "", "night": False, "sunny": False, "wet": 0.9},
    "fog": {"kind": "fog", "level": 1, "wind": 0, "temp": "", "night": False, "sunny": False, "wet": 0.0},
    "wind": {"kind": "clear", "level": 1, "wind": 2, "temp": "", "night": False, "sunny": True, "wet": 0.0},
    "hot": {"kind": "clear", "level": 1, "wind": 0, "temp": "hot", "night": False, "sunny": True, "wet": 0.0},
    "night": {"kind": "clear", "level": 1, "wind": 0, "temp": "cold", "night": True, "sunny": False, "wet": 0.0},
    "hail": {"kind": "hail", "level": 2, "wind": 1, "temp": "", "night": False, "sunny": False, "wet": 0.4},
    "freezing": {"kind": "freezing", "level": 2, "wind": 0, "temp": "cold", "night": False, "sunny": False, "wet": 0.5},
}
STATES = ("working", "thinking", "needs_you", "done", "idle", "party", "passed", "comeback", "bug", "tableflip",
          "compacting", "fresh", "limited", "rainstart", "snowstart")
MUSIC = {"title": "Baka Mitai", "artist": "Takaya Kuroda", "art": ""}
KINO = {"title": "Группа крови", "artist": "Kino", "art": ""}


def views():
    """(name, view, music, egg, game, render kwargs) for every case worth pinning down."""
    out = []
    for st in STATES:                                           # every state, in every weather
        for sk in SKIES:
            out.append((f"{st}/{sk}", {"state": st, "sky": SKIES[sk], "thunder": sk == "storm"}, None, "", "", {}))
    for st in ("working", "idle", "done", "thinking"):          # the extras
        for name, extra in (("santa", {"hat": "santa"}), ("birthday", {"hat": "birthday"}),
                            ("pumpkin", {"hat": "pumpkin"}), ("newyear", {"hat": "newyear"}),
                            ("tired", {"tired": 2, "sweaty": True}), ("agents", {"agents": 3}),
                            ("late", {"prop": "coffee"}), ("terminal", {"prop": "terminal"}),
                            ("magnifier", {"prop": "magnifier"}), ("globe", {"prop": "globe"}),
                            ("wrench", {"prop": "wrench"}), ("noip", {"ip": ""})):
            out.append((f"{st}/{name}", {"state": st, **extra}, None, "", "", {}))
    for nap in (("napping", {"napping": True, "headline": "Napping since 14:20"}),
                ("nap-limit5", {"state": "limited", "limit": "5h", "napping": True}),
                ("nap-limit7", {"state": "limited", "limit": "7d", "days_left": 3, "napping": True})):
        for sk in ("clear", "rain", "snow", "night"):
            v = {"state": "idle", "sky": SKIES[sk], **nap[1]}
            out.append((f"{nap[0]}/{sk}", v, None, "", "", {}))
    for lim in (("limit5", {"limit": "5h"}), ("limit7", {"limit": "7d", "days_left": 3})):
        out.append((lim[0], {"state": "limited", **lim[1]}, None, "", "", {}))
    eggs = (("", [None]), ("blasphemous", [None]), ("metro", [None]), ("kino", [None]),
            ("yakuza", ["karaoke", "ramen", "smoke", "beach", "street", "disco"]), ("expedition33", ["camp", "esquie"]))
    for egg, scenes in eggs:                                    # music, games and their scenes
        for sc in scenes:
            for st in ("idle", "working", "thinking", "done", "needs_you", "party"):
                for sk in ("clear", "rain", "snow"):
                    for mu in (None, MUSIC):
                        v = {"state": st, "sky": SKIES[sk]}
                        if sc:
                            v["eggscene"] = sc
                        if egg == "kino" and not mu:                # Kino only ever comes from its music
                            mu = KINO
                        game = "" if mu else ("Yakuza 0" if egg else "")
                        out.append((f"egg:{egg or '-'}/{sc or '-'}/{st}/{sk}/{'music' if mu else 'game'}",
                                    v, mu, egg, game, {}))
    for st in ("working", "idle", "done"):                      # hand-overs: rotated, and the raw colours
        out.append((f"{st}/start777", {"state": st}, None, "", "", {"start_ms": 777}))
        out.append((f"{st}/raw", {"state": st}, None, "", "", {"correct": False}))
    return out


def run():
    render_gif, apply_outside, EGG_NAMES = api()
    sums = {}
    for name, extra, music, egg, game, kw in views():
        v = apply_outside({**BASE, **extra}, music, egg, game or EGG_NAMES.get(egg, ""))
        random.seed(1234)
        data, _ = render_gif(v, **kw)
        sums[name] = hashlib.sha256(data).hexdigest()[:16]
    return sums


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    sums = run()
    if mode == "save":
        OUT.write_text(json.dumps(sums, indent=0, sort_keys=True))
        print(f"saved {len(sums)} checksums to {OUT.name}")
    else:
        old = json.loads(OUT.read_text())
        changed = [k for k in sums if old.get(k) != sums[k]]
        missing = [k for k in old if k not in sums]
        for k in changed:
            print("changed:", k)
        for k in missing:
            print("missing:", k)
        print(f"{len(sums)} views, {len(changed)} changed, {len(missing)} missing")
        sys.exit(1 if changed or missing else 0)
