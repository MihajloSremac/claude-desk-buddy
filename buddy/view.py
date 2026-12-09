"""State → view: reads the session files and the status line copy and decides what the screen shows
(state, headline, limits, hat, weather, napping...). A view is a plain dict the renderer draws."""

import calendar
import json
import os
import time
from pathlib import Path

from buddy.ci import ci_status, running_text
from buddy.config import (AGENTS, CONFIG, LAST_SEEN, SESSION_STATUS, SESSIONS, STATE_DIR, STATUS, _load, _write_json,
                           log)
from buddy.eggs import EGGS, egg_for_music
from buddy.eggs.base import Egg
from buddy.hooks import REACTION_SECS, REST_SECS, STREAK, WEATHER_REACTION_SECS, git_re
from buddy.moments import (break_due, christmas, dog_visit, easter, easter_greeting, new_year, new_year_greeting,
                            rare_moment, season)
from buddy.outside import outside
from buddy.uncommitted import PILE_SECS, age_text, pile_size, pile_text, uncommitted
from buddy.weather import RAINY, WEATHER_FILE, sky_for, weather


def fmt_left(ts, now=None):
    """Countdown, coarse enough that it only changes every ~10 minutes."""
    s = max(0, int(float(ts) - (now or time.time())))
    m = s // 60
    if m >= 48 * 60:
        return f"{m // 1440}d"
    if m >= 24 * 60:
        return f"{m // 1440}d{(m % 1440) // 60}h"
    if m > 50:                                          # (51..59 rounded up would read "60m")
        m = max(m, 60)
        return f"{m // 60}h{(m % 60) // 10 * 10:02d}"
    return f"{(m + 9) // 10 * 10}m" if m >= 10 else f"{m}m"


PRIORITY = {"needs_you": 4, "working": 3, "thinking": 3, "compacting": 3, "done": 2, "idle": 1}


def since(ts):
    """'since 14:20', or 'since Tue 14:20' when it wasn't today."""
    lt = time.localtime(ts)
    fmt = "%H:%M" if time.strftime("%F", lt) == time.strftime("%F") else "%a %H:%M"
    return "since " + time.strftime(fmt, lt)


def effective(rec, now):
    """Apply time-based transitions to one session record → (state, headline, detail). Also notes on the record
    (a copy, read fresh each time) the tool to show, "_tool", and the time of its last news, "ts"."""
    state = rec.get("state", "idle")
    head, detail = rec.get("headline", "Waiting for Claude"), rec.get("detail", "")
    rec["_tool"] = rec.get("tool", "")
    if state in ("working", "thinking", "compacting", "needs_you"):
        stopped = interrupted(rec.get("transcript"), rec.get("ts", 0))
        if stopped:                                             # you pressed Esc: your turn
            state, head, detail, rec["ts"], rec["_tool"] = "done", "Stopped", "Your turn", stopped, ""
    agents = rec.get("_agents") or []
    if agents and state != "needs_you":                         # sub-agents at work (background ones too)
        a = agents[0]
        if state not in ("working", "thinking", "compacting") or a.get("ts", 0) > rec.get("ts", 0):
            state, rec["_tool"] = "working", a.get("tool") or "Agent"
            head = a.get("headline") or ("Agents at work" if len(agents) > 1 else "An agent at work")
            detail = a.get("detail") or a.get("type", "")
            rec["ts"] = max(rec.get("ts", 0), a.get("ts", 0))
            return state, head, detail
    age = now - rec.get("ts", 0)
    if state in ("working", "thinking", "compacting") and age > 600:   # session died mid-turn
        state, head, detail = "idle", "Napping " + since(rec.get("ts", now)), ""
    if state == "done" and age > 180:                           # nap after 3 min
        state, head, detail = "idle", "Napping " + since(rec.get("ts", now)), ""
    if state == "working" and rec.get("tool") == "Bash" and age >= 30:   # a long build / install / test run
        run = "running 30s" if age < 60 else f"running {int(age // 60)}m"
        detail = f"{run} · {detail}" if detail else run
    if state == "needs_you" and age >= 60:                      # counts up once a minute
        m = int(age // 60)
        wait = f"waiting {m}m" if m < 60 else f"waiting {m // 60}h{m % 60:02d}"
        detail = f"{wait} · {detail}" if detail else wait
    return state, head, detail


def is_night(now):
    h = time.localtime(now).tm_hour
    return h >= 23 or h < 7


NIGHT_GRACE = 180                       # at night, napping stays lit this long before the screen goes dark


def napping_for(sessions, now):
    """Seconds since the mascot fell asleep: 3 min after the last activity, or since the last session closed."""
    if sessions:
        return now - max(r.get("ts", 0) for r in sessions) - 180
    try:
        return now - float(LAST_SEEN.read_text())
    except (OSError, ValueError):
        return 1e9


def dark(state, nap, now):
    return state in ("idle", "limited") and is_night(now) and nap >= NIGHT_GRACE


def occasion(now, birthday="", style="western"):
    """'birthday', 'newyear', 'santa', 'pumpkin' or '' for today's date (style: "christmas" in the settings; the
    Orthodox New Year gets the party hat too)."""
    lt = time.localtime(now)
    md = f"{lt.tm_mon:02d}-{lt.tm_mday:02d}"
    if birthday and md == birthday:
        return "birthday"
    if md in ("12-31", "01-01") or (style == "orthodox" and md in ("01-13", "01-14")):
        return "newyear"
    if lt.tm_mon == 12 and lt.tm_mday <= 26:
        return "santa"
    if lt.tm_mon == 10 and lt.tm_mday >= 24:
        return "pumpkin"
    return ""


def tiredness(now):
    """0 = fresh, 1 = 2h of work without a 15-min break, 2 = 3h+."""
    st = _load(STREAK)
    if now - st.get("last", 0) > REST_SECS:
        return 0
    worked = now - st.get("start", now)
    return 2 if worked >= 3 * 3600 else 1 if worked >= 2 * 3600 else 0


AGENT_QUIET = 20 * 60                   # a sub-agent silent this long is gone (its SubagentStop went missing)


def live_agents(sid, now):
    """This session's sub-agents still at work, the latest news first."""
    out = []
    for f in AGENTS.glob(f"{sid}~*.json"):
        try:
            seen = f.stat().st_mtime
        except OSError:
            continue
        if now - seen > AGENT_QUIET:
            f.unlink(missing_ok=True)
            continue
        rec = _load(f)
        out.append({**rec, "ts": rec.get("ts") or rec.get("since") or seen})
    return sorted(out, key=lambda a: -a["ts"])


_tails = {}


def interrupted(path, since):
    """When you pressed Esc to stop Claude, if that came after `since` (the session's last hook), else None. Claude
    Code runs no hook for it, but the transcript says so: "[Request interrupted by user]"."""
    if not path:
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    key = (path, st.st_mtime_ns, st.st_size)
    if key not in _tails:
        if len(_tails) > 16:
            _tails.clear()
        _tails[key] = _last_interrupt(path, st.st_size)
    t = _tails[key]
    return t if t and t > since - 0.2 else None             # (a new prompt since then: not any more)


def _last_interrupt(path, size):
    """The time of the transcript's last message if that's you stopping Claude, else None."""
    try:
        with open(path, "rb") as fh:
            fh.seek(max(0, size - 65536))
            lines = fh.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return None
    for line in reversed(lines[-60:]):
        if '"user"' not in line and '"assistant"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") not in ("user", "assistant") or r.get("isSidechain") or r.get("isMeta"):
            continue
        c = (r.get("message") or {}).get("content")
        text = c if isinstance(c, str) else next((x.get("text", "") for x in c or [] if isinstance(x, dict)
                                                  and x.get("type") == "text"), "")
        if r["type"] != "user" or not str(text).startswith("[Request interrupted"):
            return None
        s = str(r.get("timestamp") or "")
        try:
            return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) + (
                float(s[19:].rstrip("Z")) if s[19:20] == "." else 0)
        except ValueError:
            return None
    return None


def load_sessions(now):
    out = []
    for f in SESSIONS.glob("*.json"):
        rec = _load(f)
        try:
            ts = rec.get("ts", 0) if rec else f.stat().st_mtime   # (unreadable: maybe just being written)
        except OSError:
            continue
        if now - ts > 12 * 3600:                                  # forgotten / crashed sessions
            f.unlink(missing_ok=True)
            (SESSION_STATUS / f.name).unlink(missing_ok=True)
            continue
        if not rec:
            continue
        rec["_sid"], rec["_agents"] = f.stem, live_agents(f.stem, now)
        out.append(rec)
    for f in SESSION_STATUS.glob("*.json"):                       # status lines of sessions long gone
        try:
            if now - f.stat().st_mtime > 12 * 3600:
                f.unlink(missing_ok=True)
        except OSError:
            pass
    return sorted(out, key=lambda r: r.get("started", 0))


def build_view(now=None, extra_reaction=None):
    """Returns (view, meta). `view` fully determines the picture; `meta` drives brightness."""
    now = now or time.time()
    st = _load(STATUS)                      # the latest status line: the limits (the account's)
    rl = st.get("rate_limits") or {}

    def pct(x):
        v = (x or {}).get("used_percentage")
        return None if v is None else max(0, min(100, int(round(float(v)))))

    raw_five = rl.get("five_hour") or {}

    def current(lim):
        """The limits are only as fresh as the last status line. Once a window's reset time has passed
        (e.g. Claude Code hasn't run for days), that window has started over: 0%, no countdown."""
        r = lim.get("resets_at")
        return {"used_percentage": 0} if r and float(r) <= now else lim

    five, week = current(raw_five), current(rl.get("seven_day") or {})
    bars = [("5h", pct(five), fmt_left(five["resets_at"], now) if five.get("resets_at") else ""),
            ("7d", pct(week), fmt_left(week["resets_at"], now) if week.get("resets_at") else "")]
    sessions = load_sessions(now)
    eff = [(r, *effective(r, now)) for r in sessions]
    if eff:
        rec, state, head, detail = max(eff, key=lambda e: (PRIORITY.get(e[1], 0), e[0].get("ts", 0)))
    else:
        try:
            head = "Napping " + since(float(LAST_SEEN.read_text()))
        except (OSError, ValueError):
            head = "Napping"
        rec, state, detail = {}, "idle", ""
    dots = [("you" if s == "needs_you" else "busy" if s in ("working", "thinking", "compacting") else "idle", r is rec)
            for r, s, _, _ in eff] if len(eff) > 1 else []
    own = _load(SESSION_STATUS / f"{rec['_sid']}.json") if rec.get("_sid") else {}
    src = own or st                         # the model and the context: the session on screen's own
    ctx = pct(src.get("context_window"))

    cfg = _load(CONFIG)
    wx = weather(now, cfg)
    wcache = _load(WEATHER_FILE) if wx else {}
    # a fresh reaction (commit / failure / limits reset / the rain starting) briefly takes over, unless someone needs you
    reaction = extra_reaction
    for key, kind, text in (("rain_started", "rainstart", "It's raining!"), ("snow_started", "snowstart", "It's snowing!")):
        ts = wcache.get(key, 0)
        if now - ts < WEATHER_REACTION_SECS and (not reaction or ts > reaction["ts"]):
            reaction = {"kind": kind, "text": text, "detail": "in " + str(cfg.get("weather", "")).split(",")[0],
                        "ts": ts, "secs": WEATHER_REACTION_SECS}
    ny = new_year(now, cfg.get("christmas", "western")) if cfg.get("fireworks", True) is not False else ""
    midnight = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
    if ny and state in ("working", "thinking", "compacting", "done") and now - midnight < 60 \
            and (not reaction or midnight > reaction["ts"]):          # at work at midnight: a party
        text, sub = new_year_greeting(ny, time.localtime(now).tm_year)
        reaction = {"kind": "party", "text": text, "detail": sub, "ts": midnight, "secs": 60}
    ci = ci_status(now) if cfg.get("ci", True) is not False else None
    if ci and ci["kind"] != "running" and (not reaction or ci["ts"] > reaction["ts"]):
        reaction = ci                                           # "CI passed!" / "CI failed"
    for r in sessions:
        x = r.get("reaction")
        if x and now - x.get("ts", 0) < REACTION_SECS and (not reaction or x["ts"] > reaction["ts"]):
            reaction = x
    if reaction and state != "needs_you" and now - reaction["ts"] < reaction.get("secs", REACTION_SECS):
        state, head, detail = reaction["kind"], reaction["text"], reaction.get("detail", "")

    if state in ("working", "thinking", "compacting", "done") and cfg.get("breaks", True) is not False:
        mins = break_due(_load(STREAK), now)                       # a small pomodoro
        if mins:
            state, head, detail = "stretch", "Time for a break", f"{mins} min of work · stretch, sip water"

    if state == "idle":
        detail = today_stats() or detail or "zzz"
    if ci and ci["kind"] == "running" and state in ("idle", "done"):
        detail = running_text(ci, now)                          # "CI running 2m · you/repo"

    p5, p7 = bars[0][1], bars[1][1]
    limit, lim_napping, days_left = "", False, 0
    for kind, p, lim in (("7d", p7, week), ("5h", p5, five)):           # the weekly wall wins: it lasts longer
        if p is not None and p >= 100 and lim.get("resets_at") and state not in ("needs_you", "fresh"):
            reset = float(lim["resets_at"])
            lim_napping = state == "idle"                                # Claude is done: nap against the wall
            limit, days_left = kind, max(1, int((reset - now) // 86400))     # matches "in 3d"
            if kind == "5h":
                head, when = "5-hour limit reached", "back at " + time.strftime("%H:%M", time.localtime(reset))
            else:
                head, when = "Weekly limit reached", "back " + time.strftime("%a %H:%M", time.localtime(reset))
            state, detail = "limited", f"{when} · in {fmt_left(reset, now)}"
            break
    napping_now = state == "idle" or lim_napping

    nap = napping_for(sessions, now)
    music, game, out_ts = outside(now, cfg)
    if out_ts:                                  # music on or a game running: you're at the computer, stay lit
        nap = min(nap, now - out_ts)
    summary = None
    if state == "idle" and not lim_napping and cfg.get("recap", True) is not False:
        summary = evening_recap(now, nap, p7)
        if summary:
            state, head, napping_now = "recap", "That's a wrap!", False
            detail = "Here's your week" if summary.get("week") else "Here's your day"
    heard = f"{music['artist']} {music['title']}" if music else ""
    egg = game[0] if game else egg_for_music(heard, cfg.get("egg_words"))
    if egg != _EGG_LOG[0]:                      # say what turned it on (or off) in the log
        why = f"game {game[1]!r}" if game else f"playing {heard!r}" if egg else "nothing matching any more"
        log(f"easter egg: {egg or 'off'} ({why})")
        _EGG_LOG[0] = egg
    fireworks = ny if state == "idle" and not lim_napping else ""
    is_dark = dark(state, nap, now) and not fireworks           # (the screen stays lit for the fireworks)
    sky = sky_for(wcache, now) if wx and not is_dark else None
    hat = occasion(now, str(cfg.get("birthday") or ""), cfg.get("christmas", "western"))
    hour = time.localtime(now).tm_hour
    prop = prop_for(rec.get("_tool", rec.get("tool", ""))) if state == "working" else ""
    if prop and prop != "buddy" and (hour >= 23 or hour < 5):
        prop = "coffee"                                         # burning the midnight oil
    calendar_ = cfg.get("christmas") if cfg.get("christmas") in ("western", "orthodox") else "western"
    eggs_day = easter(now, calendar_) if cfg.get("easter", True) is not False and state == "idle" \
        and not lim_napping else None                         # Good Friday to Easter Monday: painted eggs
    if fireworks:
        head, detail = new_year_greeting(fireworks, time.localtime(now).tm_year)
    elif hat == "birthday" and state == "idle":
        head = "Happy birthday!"
    elif eggs_day is not None and eggs_day >= 0:                # from Easter Sunday: the greeting
        head, sub = easter_greeting(calendar_)
        detail = sub or detail
    model = (src.get("model") or {}).get("display_name") or "Claude"
    project = rec.get("project") or os.path.basename(((st.get("workspace") or {}).get("project_dir") or "").rstrip("/"))
    view = {"state": state, "headline": head, "detail": detail, "model": model, "project": project,
            "bars": bars, "ctx": ctx, "dots": dots,
            "sweaty": max(p5 or 0, p7 or 0) >= 80 or (sky or {}).get("temp") == "hot",
            "sky": sky,
            "prop": prop,
            "hat": hat,
            "agents": min(4, max(rec.get("agents", 0), len(rec.get("_agents") or []))) if state == "working" else 0,
            "weather": wx if napping_now and not is_dark else None,
            "limit": limit, "napping": lim_napping, "days_left": days_left,
            "tired": tiredness(now) if state in ("working", "thinking") else 0,
            "trail": (rec.get("trail") or []) if state == "working" else [],
            # the screen is dark at night while idle, so don't keep re-uploading a clock nobody sees
            "clock": time.strftime("%H:%M", time.localtime(now)) if napping_now and not is_dark else "",
            "date": time.strftime("%a %d %b", time.localtime(now)) if napping_now else ""}
    if summary:
        view["recap"] = summary
    if fireworks:
        view["fireworks"] = fireworks                           # New Year: fireworks over the nap
    if eggs_day is not None:
        view["easter"] = True                                   # a basket of painted eggs beside the nap
    weekly_pace = pace_at_reset(p7, week, 7 * 86400, now)
    if weekly_pace:
        view["pace"] = [None, weekly_pace]                      # where the weekly limit is heading by its reset
    if not egg and cfg.get("uncommitted", True) is not False and state in ("working", "thinking", "done", "idle"):
        u = uncommitted(rec.get("cwd"), now)                    # work not on the remote for hours: a pile of papers
        if u and now - u["since"] >= PILE_SECS:
            view["pile"] = pile_size(u)
            if state == "idle" and not (ci and ci["kind"] == "running") and not view.get("card"):
                view["detail"] = f"{pile_text(u)} · {age_text(now - u['since'])}"
    if (ctx or 0) >= HEAVY_CTX and state in ("working", "thinking"):
        view["heavy"] = True                                    # the context is nearly full: a big backpack
    # now and then: a bird, a UFO, a shooting star; one of your dogs; the season (buddy/moments.py)
    nap_scene = state == "idle" and not lim_napping and not music
    calm = not sky or (sky["kind"] not in RAINY + ("snow", "fog") and not sky["wind"])
    view["moment"] = view["dog"] = view["season"] = ""
    lt_now = time.localtime(now)
    scene = EGGS[egg].scene(view, now) if egg in EGGS else None      # eggs with several scenes pick one
    if scene:
        view["eggscene"] = scene
    if egg in EGGS and not is_dark:                     # in an easter egg: your dog stays with it through the work,
        busy = state in ("working", "thinking")         # and its outdoor scenes get the bird, the UFO, the star
        if state == "idle" and not lim_napping and EGGS[egg].outdoor(view):
            view["moment"] = rare_moment(now, True, sky)
            if view["moment"] == "star" and not EGGS[egg].starry(view):
                view["moment"] = "ufo"
        elif busy and EGGS[egg].outdoor(view):
            view["moment"] = rare_moment(now, False, sky)
        if view["moment"] == "bird" and sky and sky["kind"] in RAINY:
            view["moment"] = ""                                     # (sheltering somewhere)
        if busy or (state == "idle" and not lim_napping and EGGS[egg].outdoor(view)):
            view["dog"] = dog_visit(now, cfg.get("dogs"))
    if not egg and not is_dark:
        if nap_scene or state in ("working", "thinking"):
            view["moment"] = rare_moment(now, nap_scene, sky)
            if view["moment"] == "bird" and sky and sky["kind"] in RAINY:
                view["moment"] = ""                                 # (under the umbrella)
            view["dog"] = dog_visit(now, cfg.get("dogs"))
        if calm and state == "idle":                              # (while it naps: busy loops must stay small)
            view["season"] = season(now, sky)
        if state == "idle" and not lim_napping and lt_now.tm_wday >= 5 and 7 <= lt_now.tm_hour < 12:
            view["weekend"] = True                                # a lazy weekend morning: blanket, coffee
            dogs = [d for d in cfg.get("dogs") or [] if isinstance(d, str)]
            if dogs and not view["dog"]:
                view["dog"] = dogs[lt_now.tm_yday % len(dogs)]  # (one of your dogs keeps it company all morning)
        if state == "idle" and not lim_napping:                 # (music or not)
            tree = christmas(now, cfg.get("christmas", "western"))
            if tree:
                view["tree"] = tree                               # a Christmas tree beside the nap
    try:                                        # a closed session counts too, or its picture's name would win forever
        closed = float(LAST_SEEN.read_text())
    except (OSError, ValueError):
        closed = 0
    last_activity = max([r.get("ts", 0) for r in sessions] + [closed])
    meta = {"quiet_for": now - last_activity, "open_sessions": len(sessions), "last_activity": last_activity,
            "napping_for": nap,
            "five_reset": raw_five.get("resets_at"), "five_pct": p5}
    if state == "needs_you":
        meta["waiting_for"] = now - rec.get("ts", now)          # (the updater pulses the screen after a while)
    apply_outside(view, music, egg, game[1] if game else "")
    return view, meta


HEAVY_CTX = 85


def pace_at_reset(p, lim, window, now):
    """Where usage lands by the window's reset at the pace so far (in %), or None this early in the window
    (too little to go on) or when it isn't heading past where it is."""
    reset = lim.get("resets_at")
    if p is None or not reset:
        return None
    elapsed = window - (float(reset) - now)
    if elapsed < window * 0.15 or p < 5:
        return None
    proj = int(round(p * window / elapsed))
    return proj if proj >= p + 5 else None


def prop_for(tool):
    """Which little item the mascot carries while working."""
    if tool == "Bash":
        return "terminal"
    if tool in ("Edit", "MultiEdit", "Write", "NotebookEdit"):
        return "pencil"
    if tool in ("Read", "Grep", "Glob"):
        return "magnifier"
    if tool in ("WebSearch", "WebFetch"):
        return "globe"
    if tool in ("Agent", "Task"):
        return "buddy"
    return "wrench"


_stats_cache = [0.0, None]
COMMIT_RE = git_re("commit")


def today_numbers():
    """Today's work, from the Claude Code transcripts (cached 5 min): sessions, tool calls, output tokens,
    commits, and active seconds (time between replies, gaps over 10 minutes left out)."""
    if time.time() - _stats_cache[0] < 300 and _stats_cache[1] is not None:
        return _stats_cache[1]
    nums = numbers_since(time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1)))
    _stats_cache[:] = [time.time(), nums]
    return nums


def numbers_since(start):
    """Work since `start` (a timestamp) from the Claude Code transcripts: sessions, tools, tokens, commits,
    active seconds, and "days": active seconds per local date ("YYYY-MM-DD")."""
    sessions, tools, out_tok, commits, seen, stamps = 0, 0, 0, 0, set(), []
    for f in (Path.home() / ".claude/projects").glob("*/*.jsonl"):
        try:
            if f.stat().st_mtime < start:
                continue
            active = False
            with f.open(errors="ignore") as fh:
                for line in fh:
                    if '"assistant"' not in line:
                        continue
                    try:
                        rec = json.loads(line)
                        ts = calendar.timegm(time.strptime(rec["timestamp"][:19], "%Y-%m-%dT%H:%M:%S"))  # UTC
                    except Exception:
                        continue
                    if ts < start:
                        continue
                    active = True
                    stamps.append(ts)
                    msg = rec.get("message") or {}
                    for c in msg.get("content") or []:
                        if isinstance(c, dict) and c.get("type") == "tool_use":
                            tools += 1
                            cmd = (c.get("input") or {}).get("command") if c.get("name") == "Bash" else None
                            if isinstance(cmd, str) and COMMIT_RE.search(cmd):
                                commits += 1
                    if msg.get("id") not in seen:
                        seen.add(msg.get("id"))
                        out_tok += (msg.get("usage") or {}).get("output_tokens", 0)
            sessions += active
        except OSError:
            continue
    stamps.sort()
    days = {}
    for a, b in zip(stamps, stamps[1:]):
        if b - a <= 600:
            day = time.strftime("%Y-%m-%d", time.localtime(a))
            days[day] = days.get(day, 0) + b - a
    return {"sessions": sessions, "tools": tools, "tokens": out_tok, "commits": commits,
            "secs": int(sum(days.values())), "days": days}


def hours_text(secs):
    h, m = divmod(int(secs) // 60, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"


def week_numbers(now, weekly_pct=None):
    """This week's numbers for Friday's recap: since Monday 00:00."""
    lt = time.localtime(now)
    monday = time.mktime(lt[:3] + (0, 0, 0, 0, 0, -1)) - lt.tm_wday * 86400
    n = numbers_since(monday)
    busiest = max(n["days"].items(), key=lambda kv: kv[1])[0] if n["days"] else ""
    stats = {"week": True, "sessions": n["sessions"], "commits": n["commits"], "time": hours_text(n["secs"]),
             "busiest": time.strftime("%A", time.strptime(busiest, "%Y-%m-%d")) if busiest else ""}
    if weekly_pct is not None:
        stats["limit"] = int(weekly_pct)
    return stats


def today_stats():
    """'3 sessions · 212 tools · 96k tok' for today."""
    n = today_numbers()
    if not n["sessions"]:
        return ""
    tok = f"{n['tokens'] / 1e6:.1f}M" if n["tokens"] >= 1e6 else f"{n['tokens'] // 1000}k"
    return f"Today: {n['sessions']} session{'s' * (n['sessions'] != 1)} · {n['tools']} tools · {tok} tok"


RECAP_FILE = STATE_DIR / "recap.json"
RECAP_HOUR, RECAP_SECS = 18, 90


def evening_recap(now, nap, weekly_pct=None):
    """The day's numbers for the recap card, for RECAP_SECS of the first nap after 18:00 (the nap has to have just
    started: nobody's there to see it after an afternoon away). Shown once a day; None otherwise. On Fridays it's
    the week's numbers instead (weekly_pct: the 7-day limit used)."""
    if time.localtime(now).tm_hour < RECAP_HOUR:
        return None
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    rec = _load(RECAP_FILE)
    if rec.get("day") != day:
        if nap > 600:
            return None
        n = today_numbers()
        if not n["sessions"]:
            return None
        stats = {"sessions": n["sessions"], "tools": n["tools"], "commits": n["commits"], "time": hours_text(n["secs"])}
        if time.localtime(now).tm_wday == 4:                    # Friday: the whole week
            stats = week_numbers(now, weekly_pct)
        rec = {"day": day, "from": now, "stats": stats}
        _write_json(RECAP_FILE, rec)
    return rec["stats"] if now - rec.get("from", 0) < RECAP_SECS else None


_EGG_LOG = [""]                                # the easter egg last logged


def apply_outside(view, music, egg, game=""):
    """Put music and easter eggs on a built view (previews use this too)."""
    view["music"], view["egg"], view["card"] = music, egg, False
    if view["state"] != "idle":
        if egg in EGGS and type(EGGS[egg]).own_sky is not Egg.own_sky:
            view["sky"] = EGGS[egg].own_sky(view.get("sky"))      # its weather at work too (Kino: snow)
        return view                                 # busy: just headphones / the outfit
    if music:                                       # a now-playing card instead of the headline
        view["card"] = True
        view["headline"], view["detail"] = music["title"], music["artist"] or "Now playing"
    if egg:                                         # its own little world; the time and weather move to the header
        view["corner"] = {"clock": view.get("clock", ""), "weather": view.get("weather")} if view.get("clock") else None
        view["clock"], view["date"], view["weather"] = "", "", None
        if egg in EGGS and EGGS[egg].outdoor(view):
            view["sky"] = EGGS[egg].own_sky(view.get("sky"))   # out in the open, it falls (some eggs pick their own)
        else:
            view["sky"] = None                      # indoors: the rain stays outside
        if game:
            view["card"] = False
            view["headline"], view["detail"] = game, EGGS[egg].subtitle(view)
    return view
