"""Claude Code desk buddy for a GeekMagic SmallTV-Ultra (240x240, stock firmware, Wi-Fi).

Shows what Claude Code is doing (with a little pixel mascot), your 5h / 7d usage limits and the
context window, by rendering an animated GIF and uploading it to the screen over the local network.

    claude_screen.py hook                 Claude Code hook (reads hook JSON on stdin) - set up by install.py
    claude_screen.py statusline           status line wrapper: saves the JSON, then runs your own status line
    claude_screen.py daemon               the screen updater (started automatically by the SessionStart hook)
    claude_screen.py find                 look for the screen on the network
    claude_screen.py set-ip 192.168.1.50  use this address instead of searching
    claude_screen.py off | on             stop driving the screen (e.g. to use its weather clock) / resume
    claude_screen.py autostart on|off     also start the updater when you log in (napping clock without Claude Code)
    claude_screen.py status               is the updater running, which screen, where's the log
    claude_screen.py preview [state]      render preview.gif + preview_sheet.png locally
"""

import sys
from pathlib import Path

from buddy.autostart import autostart
from buddy.config import DEVICE_FILE, DISABLED_FILE, H, LOG_FILE, STATE_DIR, W
from buddy.daemon import daemon
from buddy.device import discover
from buddy.hooks import hook
from buddy.eggs import EGG_NAMES
from buddy.process import _running, ensure_daemon, stop_daemon
from buddy.render.gif import render_gif
from buddy.statusline import statusline
from buddy.view import apply_outside, build_view


def preview(state=None, extras=()):
    """extras: key=value overrides, e.g. hat=birthday tired=2 clock=14:05 trail=Read,Grep,Edit agents=3 weather=rain:7"""
    view, _ = build_view()
    if state:
        state, _, prop = state.partition(":")
        view["state"], view["prop"] = state, prop or "pencil"
        samples = {"working": ("Editing claude_screen.py", "~/projects/desk-buddy"),
                   "thinking": ("Thinking…", ""), "needs_you": ("Needs your approval", "Bash: git push"),
                   "done": ("Done", "Your turn"), "idle": ("Napping", "Today: 3 sessions · 212 tools · 96k tok"),
                   "limited": ("5-hour limit reached", "back at 15:40 · in 1h20"), "party": ("Committed!", "git commit -m 'Add mascot'"),
                   "bug": ("Oops, that failed", "npm test"), "fresh": ("Fresh limits!", "5h window reset"),
                   "passed": ("Tests passed!", "pytest -q"), "comeback": ("Finally, tests pass!", "pytest -q"),
                   "tableflip": ("3 fails in a row!", "npm run build"),
                   "compacting": ("Tidying up memory…", "compacting the conversation"),
                   "stretch": ("Time for a break", "30 min of work · stretch, sip water"),
                   "friday": ("Pushed on a Friday?!", "git push"), "recap": ("That's a wrap!", "Here's your day")}
        view["headline"], view["detail"] = samples.get(state, ("", ""))
    if all(b[1] is None for b in view["bars"]):
        view["bars"], view["ctx"] = [("5h", 64, "2h10"), ("7d", 23, "2d4h")], 48
    view["dots"] = view["dots"] or [("busy", True), ("you", False), ("idle", False)]
    if view["state"] != "working":
        view["trail"] = []
    view["music"], view["egg"], view["card"] = None, "", False
    view["moment"], view["dog"], view["season"] = "", "", ""    # moment=bird|ufo|star dog=blue|pied|red season=autumn...
    view.pop("tree", None)                                     # tree=tree|presents
    view.pop("weekend", None)                                  # weekend=1
    view.pop("fireworks", None)                                # fireworks=western|orthodox
    view.pop("easter", None)                                   # easter=1
    if view["state"] == "recap":
        view["recap"] = {"sessions": 4, "tools": 212, "commits": 3, "time": "5h 20m"}
        view["clock"] = view["date"] = ""
        view["weather"] = None
    music, egg = None, ""
    for kv in extras:
        k, _, v = kv.partition("=")
        if k == "sky":                                  # sky=rain:2 (then sky.wind=2, sky.temp=cold, sky.wet=0.8 ...)
            kind, _, lvl = v.partition(":")
            view["sky"] = {"kind": kind, "level": int(lvl or 1), "wind": 0, "temp": "", "night": False,
                           "sunny": kind == "clear", "wet": 0}
        elif k.startswith("sky."):
            sub = k[4:]
            view["sky"] = view.get("sky") or {"kind": "cloudy", "level": 1, "wind": 0, "temp": "", "night": False,
                                              "sunny": False, "wet": 0}
            view["sky"][sub] = float(v) if sub == "wet" else int(v) if v.isdigit() else v
        elif k == "music":                              # music=Song|Artist
            t, _, a = v.partition("|")
            music = {"title": t, "artist": a, "art": ""}
        elif k == "pace":                               # pace=80,120: where each limit lands by its reset
            view[k] = [int(x) if x.isdigit() else None for x in v.split(",")]
        elif k == "egg":                                # egg=<a key in buddy/eggs: metro, yakuza...>
            egg = v
        elif k == "weather":                            # weather=rain:7
            icon, _, t = v.partition(":")
            view[k] = {"icon": icon, "t": int(t or 0), "u": "°"}
        else:
            view[k] = int(v) if v.isdigit() else v.split(",") if k == "trail" else v
    if music or egg:
        apply_outside(view, music, egg, EGG_NAMES.get(egg, ""))
    from PIL import Image
    data, frames = render_gif(view, correct=False)
    out = Path.cwd()
    (out / "preview.gif").write_bytes(data)
    k = min(4, len(frames))
    sheet = Image.new("RGB", (W * k + 10 * (k - 1), H), (90, 90, 90))
    for j in range(k):
        sheet.paste(frames[j * len(frames) // k], (j * (W + 10), 0))
    sheet.resize((sheet.width * 2, H * 2), Image.NEAREST).save(out / "preview_sheet.png")
    print(f"{view['state']}: {len(frames)} frames, {len(data) // 1024}KB -> preview.gif, preview_sheet.png")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd == "hook":
        try:
            hook()
        except Exception:
            pass        # never disturb Claude Code
    elif cmd == "statusline":
        statusline()
    elif cmd == "daemon":
        daemon()
    elif cmd == "find":
        ip = discover()
        if ip:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            DEVICE_FILE.write_text(ip)
        print(f"screen found at {ip}" if ip else "no screen found on this network "
              "(same router? not a guest Wi-Fi? try: set-ip <address shown on the screen>)")
    elif cmd == "set-ip" and arg:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        DEVICE_FILE.write_text(arg.strip())
        stop_daemon()
        print("saved; the updater restarts with the next Claude session")
    elif cmd == "off":
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        DISABLED_FILE.write_text("off")
        stop_daemon()
        print("off - the screen is yours again (`on` to resume)")
    elif cmd == "on":
        DISABLED_FILE.unlink(missing_ok=True)
        ensure_daemon()
        print("on")
    elif cmd == "start":                         # what login autostart runs: start the updater unless it's off
        ensure_daemon()
    elif cmd == "autostart" and arg in ("on", "off"):
        on = autostart(arg == "on")
        print("autostart on: the updater starts when you log in, so the napping clock shows without Claude Code"
              if on else "autostart off: the updater starts with your first Claude Code session")
        if on:
            ensure_daemon()
    elif cmd == "autostart":                     # no on/off: just say how it's set
        print("on" if autostart() else "off")
    elif cmd == "status":
        print(f"updater running: {_running()}; screen: {DEVICE_FILE.read_text().strip() if DEVICE_FILE.exists() else 'not found yet'}"
              f"; off: {DISABLED_FILE.exists()}; autostart: {'on' if autostart() else 'off'}; log: {LOG_FILE}")
    elif cmd == "preview":
        preview(arg, sys.argv[3:])
    else:
        print(__doc__)
