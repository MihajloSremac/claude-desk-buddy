"""The updater: one background process per computer that redraws on changes and uploads to the screen."""

import json
import socket
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

from buddy.config import BRIGHTNESS_FILE, CONFIG, DEVICE_FILE, DISABLED_FILE, HOST_ID, PORT, STATE_DIR, _load, log
from buddy.device import Device, discover
from buddy.goodbye import watch
from buddy.render.frame import drawing
from buddy.render.gif import render_gif, timeline
from buddy.view import NIGHT_GRACE, build_view, is_night

CONTINUE_EVERY = 15             # seconds between updates that keep the same animation (each upload freezes it)
PULSE_AFTER, PULSE_EVERY = 120, 60      # waiting for you this long: flash the screen, again every minute
PULSE_FOR = 30 * 60                     # ...for half an hour at most (you're not there)


def pulse_level(normal):
    """How bright the attention pulse flashes: well above your usual level, whatever that is."""
    return min(255, max(normal * 3, normal + 60, 90))


def rolled_over(window, reset, pct, now):
    """Follows the running 5h window, (its reset time, % used), to catch the moment it ends. Returns (celebrate,
    window). Each window ends once: Claude Code reports nothing, or the old time, until you next write to it."""
    celebrate = False
    if window and now >= window[0]:
        celebrate, window = window[1] >= 10, None            # (only after real use)
    if reset and float(reset) > now:
        window = (float(reset), pct or 0)
    return celebrate, window


def wanted_brightness(normal, meta, view, now=None):
    """Full brightness while anything happens; dim after 30 quiet minutes; dark at night 3 min into a nap."""
    if view["state"] not in ("idle", "limited") or view.get("fireworks"):
        return normal
    now = now or time.time()
    # how long it has visibly been napping: since it fell asleep, or since the updater started (e.g. at login)
    nap = min(meta.get("napping_for", 1e9), meta.get("uptime", 1e9))
    if is_night(now):
        return 0 if nap >= NIGHT_GRACE else normal
    if nap > 1800:
        return max(1, normal // 4)
    return normal


def daemon():
    lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        lock.bind(("127.0.0.1", PORT))           # one updater per computer
    except OSError:
        return
    lock.listen(8)
    lock.setblocking(False)

    ip = DEVICE_FILE.read_text().strip() if DEVICE_FILE.exists() else None
    if not ip:
        log("looking for the screen…")
        ip = discover()
        if ip:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            DEVICE_FILE.write_text(ip)
    dev = Device(ip or "0.0.0.0")
    last_key, last_push, fails, ready, owner_ok = None, 0.0, 0, False, False
    normal_brt, cur_brt, brt_checked, managing = None, None, 0.0, False
    window, fresh = None, None
    shown, est_render = None, 1.0                  # what's playing on the screen, and how long a render takes
    started, last_pulse, last_error = time.time(), 0.0, ""
    pc = {"away": False, "back": False}

    def away():                                  # shutting down, logging off, going to sleep: the screen goes dark
        pc["away"] = True                        # (rather than stay frozen on the last picture)
        if _load(CONFIG).get("off_with_pc", True) is False:
            return
        try:
            if dev.owner()[1] in (None, HOST_ID):      # (only if it's showing this computer)
                dev.get("/set?brt=0", timeout=3)
                log("computer going away: screen dark")
        except Exception as e:
            log("computer going away; couldn't darken the screen:", e)

    def back():
        pc["away"], pc["back"] = False, True
        log("computer back")

    def asked_to_stop(wait=0.0):
        """Waits `wait` seconds, listening all along: True once `off` pokes us with "stop" (or says so on disk)."""
        until = time.time() + wait
        while True:
            try:
                while True:                          # (hooks knock too, to see if we're here: take them all)
                    conn, _ = lock.accept()
                    conn.settimeout(0.5)
                    try:
                        msg = conn.recv(16)
                    except OSError:
                        msg = b""
                    conn.close()
                    if msg.startswith(b"stop"):
                        log("stopping")
                        return True
            except BlockingIOError:
                pass
            if DISABLED_FILE.exists():
                log("turned off")
                return True
            if time.time() >= until:
                return False
            time.sleep(0.5)

    def leave():                                     # turned off: don't leave the screen dimmed or dark
        try:
            if managing and normal_brt and cur_brt != normal_brt:
                dev.get(f"/set?brt={normal_brt}", timeout=3)
        except Exception:
            pass

    watch(away, back)
    log("claude-screen updater on", socket.gethostname(), f"({HOST_ID}), screen at", dev.ip)
    while True:
        if asked_to_stop():
            return leave()
        if pc["away"]:                           # (on its way out: don't light the screen up again)
            time.sleep(1)
            continue
        if pc["back"]:                           # woke up: read the screen afresh, bring the light back
            pc["back"], ready, managing, last_key, shown = False, False, False, None, None
        try:
            if not ready:
                dev.setup()
                cur_brt = int(json.loads(dev.get("/brt.json")).get("brt", 100))
                if normal_brt is None:      # remembered across restarts, so a dimmed screen never becomes "normal"
                    saved = BRIGHTNESS_FILE.read_text().strip() if BRIGHTNESS_FILE.exists() else ""
                    normal_brt = int(saved) if saved.lstrip("-").isdigit() else cur_brt
                    if normal_brt <= 0:     # a dark "normal" would leave the screen black for good
                        normal_brt = cur_brt if cur_brt > 0 else 50
                    BRIGHTNESS_FILE.write_text(str(normal_brt))
                    log("normal brightness", normal_brt)
                ready = True
            now = time.time()
            view, meta = build_view(now, fresh)
            view["ip"] = dev.ip
            meta["uptime"] = now - started
            # 5h window rolled over after real use → celebrate briefly
            celebrate, window = rolled_over(window, meta["five_reset"], meta["five_pct"], now)
            if celebrate:
                fresh = {"kind": "fresh", "text": "Fresh limits!", "detail": "5h window reset", "ts": now}
                view, meta = build_view(now, fresh)
                view["ip"] = dev.ip
                meta["uptime"] = now - started

            key = json.dumps(view, sort_keys=True)
            tl = timeline(view) if key != last_key else None
            # Every upload freezes the animation for a few seconds (the screen can't play and receive at once), so
            # updates that keep the same animation (new text, another tool) wait a little longer between them.
            gap = CONTINUE_EVERY if shown and shown["timeline"] == tl else 5
            if key != last_key and now - last_push >= gap:
                o_ts, o_host = dev.owner()
                owner_ok = o_host in (None, HOST_ID) or meta["last_activity"] >= o_ts
                if owner_ok:
                    start, cont = 0, bool(shown and shown["timeline"] == tl)
                    if cont:    # same animation: carry on from where it'll stop when the upload begins
                        start = int((shown["start"] + (time.time() + est_render - shown["t_set"]) * 1000) % shown["loop"])
                    t0 = time.time()
                    data, _ = render_gif(view, start_ms=start)
                    est_render = time.time() - t0
                    up, t_set = dev.show(data, meta["last_activity"])
                    shown = {"timeline": tl, "start": start, "t_set": t_set, "loop": drawing.loop_ms}
                    log(f"pushed {view['state']:9} {view['headline']!r} {len(data) // 1024}KB in {up:.1f}s"
                        + (" (continued)" if cont else ""))
                    last_key, last_push, fails = key, time.time(), 0
                else:
                    last_push, shown = now, None  # another computer was active more recently; check again later

            # Brightness belongs to whichever computer's picture is on the screen.
            if owner_ok and dev.current:
                if not managing:                 # just (re)gained the screen: read its level, don't adopt it
                    cur_brt = int(json.loads(dev.get("/brt.json")).get("brt", cur_brt))
                    managing, brt_checked = True, now
                elif now - brt_checked > 60:
                    brt_checked = now
                    o_ts, o_host = dev.owner()   # another computer may have taken over meanwhile
                    if o_host not in (None, HOST_ID):
                        owner_ok = managing = False
                    else:                        # someone changed brightness in the device's own menu?
                        dev_brt = int(json.loads(dev.get("/brt.json")).get("brt", cur_brt))
                        # The screen reports 0 back as -10 (both mean dark), so that's not a change. And a
                        # dark level is never a sensible "normal": only bright levels are adopted.
                        if dev_brt != cur_brt and not (dev_brt <= 0 and cur_brt <= 0):
                            cur_brt = dev_brt
                            if dev_brt > 0:
                                normal_brt = dev_brt
                                BRIGHTNESS_FILE.write_text(str(normal_brt))
                                log("brightness changed on the device; new normal", normal_brt)
                if managing:
                    brt = wanted_brightness(normal_brt, meta, view, now)
                    if brt != cur_brt and not pc["away"]:
                        dev.get(f"/set?brt={brt}")
                        log("brightness", cur_brt, "->", brt)
                        cur_brt = brt
                    # Waiting on you for a while: three quick flashes now and then, to catch the corner of your eye.
                    if (view["state"] == "needs_you" and meta.get("waiting_for", 0) >= PULSE_AFTER
                            and meta.get("waiting_for", 0) < PULSE_FOR
                            and now - last_pulse >= PULSE_EVERY and not pc["away"]
                            and _load(CONFIG).get("pulse", True) is not False):
                        last_pulse, hi = now, pulse_level(normal_brt)
                        for _ in range(3):
                            dev.get(f"/set?brt={hi}")
                            time.sleep(0.3)
                            dev.get(f"/set?brt={cur_brt}")
                            time.sleep(0.3)
            else:
                managing = False
        except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
            fails += 1
            shown = None
            log("device error:", e)
            ready = False
            if fails >= 3:
                found = discover()
                if found and found != dev.ip:
                    log("screen found at", found)
                    dev.ip = found
                    STATE_DIR.mkdir(parents=True, exist_ok=True)
                    DEVICE_FILE.write_text(found)
                elif not found:
                    log("screen not on this network; checking again in 5 min")
                    if asked_to_stop(300):
                        return
                fails = 0
            if asked_to_stop(10):
                return
            continue
        except Exception:                        # anything else: say what, carry on (a dead updater freezes the screen)
            if traceback.format_exc() != last_error:             # (once: it may repeat every 10 s)
                last_error = traceback.format_exc()
                log("updater error:\n" + last_error)
            shown, ready = None, False
            if asked_to_stop(10):
                return
            continue
        time.sleep(1)
