"""Things that happen now and then, decided from the clock alone: the same minute always gives the same answer,
so the view (and the picture on the screen) only changes when one starts or ends.

- rare moments: a bird lands on its head, a UFO stops by, a shooting star (about one every hour)
- your dogs: one of them keeps it company for a while (`"dogs"` in the settings file)
- the break nudge: every 30 minutes of nonstop work it stretches and holds up a glass of water
- the season: autumn leaves, spring blossoms, fireflies on summer evenings
- the days: the Christmas tree, New Year's fireworks, your slava
"""

import random
import time

RARE_SLOT, RARE_CHANCE, RARE_SECS = 15 * 60, 0.3, 75        # ~one moment an hour, each on screen for 75 s
DOG_SLOT, DOG_CHANCE = 20 * 60, 0.5                         # a dog visits about half the time, 20 min at a go
BREAK_EVERY, BREAK_SECS = 30 * 60, 45                       # a small pomodoro: a nudge after every 30 min of work
DOG_COATS = ("blue", "pied", "red")                         # see buddy/render/dogs.py


def _rnd(kind, slot):
    return random.Random(f"{kind}:{slot}")


def rare_moment(now, napping, sky=None):
    """'' or the moment happening now. Napping it can be a bird, a UFO or (on a clear night) a shooting star;
    awake, a bird rides along on its head."""
    slot, into = divmod(int(now), RARE_SLOT)
    r = _rnd("rare", slot)
    if r.random() >= RARE_CHANCE:
        return ""
    start = r.randrange(RARE_SLOT - RARE_SECS)
    if not start <= into < start + RARE_SECS:
        return ""
    kind = r.choice(("bird", "bird", "ufo", "star"))
    if not napping:
        return "bird"
    if kind == "star" and not (sky and sky.get("night") and sky.get("kind") == "clear"):
        return "ufo"
    return kind


def dog_visit(now, dogs):
    """Which of your dogs is around right now ('' for none). `dogs`: coats from the settings, e.g.
    ["blue", "pied", "red"]; unknown names are skipped."""
    dogs = [d for d in (dogs or []) if d in DOG_COATS] if isinstance(dogs, list) else []
    if not dogs:
        return ""
    r = _rnd("dog", int(now) // DOG_SLOT)
    return r.choice(dogs) if r.random() < DOG_CHANCE else ""


def break_due(streak, now):
    """Time for a little break? `streak` is the continuous-work clock ({"start", "last"} from hooks.py): every
    BREAK_EVERY of it, for BREAK_SECS. → minutes worked, or 0."""
    from buddy.hooks import REST_SECS
    if not streak or now - streak.get("last", 0) > REST_SECS:
        return 0
    worked = now - streak.get("start", now)
    if worked >= BREAK_EVERY and worked % BREAK_EVERY < BREAK_SECS:
        return int(worked // 60)
    return 0


CHRISTMAS = {                       # tree up (from, to: (month, day)), presents under it (days)
    "western": (((12, 18), (1, 1)), ((12, 24), (12, 25))),
    "orthodox": (((1, 1), (1, 14)), ((1, 6), (1, 7))),     # New Year's tree to the Orthodox New Year; Badnje veče, Božić
}


def christmas(now, style="western"):
    """'tree', 'presents' (the tree with presents under it) or '' for today. style: "western", "orthodox" or
    False ("christmas" in claude-screen.json)."""
    if style not in CHRISTMAS:
        return ""
    lt = time.localtime(now)
    md = (lt.tm_mon, lt.tm_mday)
    (start, end), (p0, p1) = CHRISTMAS[style]
    up = start <= md <= end if start <= end else (md >= start or md <= end)    # (it can span the new year)
    if not up:
        return ""
    return "presents" if p0 <= md <= p1 else "tree"


NEW_YEAR_SECS = 30 * 60                     # fireworks for the first half hour of the year


def new_year(now, style="western"):
    """'western' in the first half hour of 1 January; 'orthodox' in that of 14 January, the Serbian New Year (with
    "christmas": "orthodox"); else ''."""
    lt = time.localtime(now)
    if lt.tm_hour != 0 or lt.tm_min * 60 + lt.tm_sec >= NEW_YEAR_SECS:
        return ""
    if (lt.tm_mon, lt.tm_mday) == (1, 1):
        return "western"
    return "orthodox" if (lt.tm_mon, lt.tm_mday) == (1, 14) and style == "orthodox" else ""


def new_year_greeting(kind, year):
    """(headline, detail) for the fireworks."""
    if kind == "orthodox":
        return "Srećna Nova godina!", f"Serbian New Year · {year}"
    return "Happy New Year!", f"Welcome, {year}"


def slava(now, day):
    """Is today your family's slava? ("slava": "MM-DD" in claude-screen.json: personal, never in the repo.)"""
    lt = time.localtime(now)
    return bool(day) and f"{lt.tm_mon:02d}-{lt.tm_mday:02d}" == str(day).strip()


def season(now, sky=None):
    """'autumn' (Oct-Nov), 'spring' (Apr-May), 'fireflies' (summer evenings) or ''."""
    lt = time.localtime(now)
    if lt.tm_mon in (10, 11):
        return "autumn"
    if lt.tm_mon in (4, 5):
        return "spring"
    if lt.tm_mon in (6, 7, 8):
        dark = sky.get("night") if sky else (lt.tm_hour >= 21 or lt.tm_hour < 5)
        return "fireflies" if dark else ""
    return ""
