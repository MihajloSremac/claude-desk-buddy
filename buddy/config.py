"""Paths, settings, the palette and small helpers that everything else shares."""

import json
import os
import socket
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent     # the repository: fonts/, claude_screen.py
ENTRY = ROOT / "claude_screen.py"                  # what hooks, the updater and autostart run

STATE_DIR = Path(os.environ.get("CLAUDE_SCREEN_DIR", Path.home() / ".cache" / "claude-screen"))
STATUS = STATE_DIR / "status.json"
DEVICE_FILE = STATE_DIR / "device_ip"
BRIGHTNESS_FILE = STATE_DIR / "normal_brightness"
DISABLED_FILE = STATE_DIR / "disabled"
LAST_SEEN = STATE_DIR / "last_seen"         # when the last session ended
SESSIONS = STATE_DIR / "sessions"           # one file per Claude Code session (hooks.py)
AGENTS = STATE_DIR / "agents"               # one per sub-agent at work: <session>~<agent>.json
SESSION_STATUS = STATE_DIR / "status"       # each session's own status line (its model, its context)
LOG_FILE = STATE_DIR / "daemon.log"
CONFIG = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "claude-screen.json"  # written by install.py
PORT = int(os.environ.get("CLAUDE_SCREEN_PORT", "47811"))  # localhost-only: "is the updater already running?"
HOST_ID = format(sum(socket.gethostname().encode()) * 2654435761 % 65536, "04x")

W = H = 240
# Colours as they should *look*; the panel washes out mid-tones, see panel_correct().
BG = (20, 20, 19)
ORANGE = (205, 65, 20)       # swatch "D" - picked on the real panel
CREAM = (240, 236, 224)
DIM = (120, 118, 110)
TRACK = (45, 44, 41)
EYE = (20, 20, 19)
GREEN, YELLOW, RED = (60, 190, 80), (240, 190, 0), (230, 40, 40)
BLUE = (60, 140, 255)

FONT_DIR = ROOT / "fonts"


def _write_file(path, data):
    """Replace a file in one go. Windows refuses while another process (the updater, another hook) has it open for
    that instant, so try again briefly rather than lose the update."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_bytes(data)
    for attempt in range(40):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 39:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.01)


def safe_name(s, fallback="default"):
    """A session or agent id as a file name."""
    return "".join(c for c in (s or fallback) if c.isalnum() or c in "-_")[:64] or fallback


def _write_json(path, obj):
    _write_file(path, json.dumps(obj).encode("ascii"))


def shorten(text, n):
    """Fit `text` in n chars: whole if it fits, else up to a comma/clause break or a whole word."""
    text = text.strip().rstrip(".")
    if len(text) <= n:
        return text
    cut = text[: n + 1]
    for mark in (", ", "; ", " - ", " — ", ": "):                # prefer a natural break
        i = cut.rfind(mark)
        if i >= n // 2:
            return text[:i]
    i = cut.rfind(" ")
    return (text[:i] if i > n // 2 else text[:n]).rstrip(",;:-—") + "…"


def _load(p):
    for _ in range(5):
        try:
            return json.loads(p.read_text(encoding="utf-8-sig"))   # (a hand-edited "Niš", saved by Notepad)
        except PermissionError:                                    # being replaced right now
            time.sleep(0.01)
        except Exception:
            break
    return {}


# All local: what the computer's media controls report (Spotify, YouTube in a browser, …) and the names of
# running programs. Nothing is sent anywhere. Off with "music": false / "games": false in claude-screen.json.

ART_FILE = STATE_DIR / "art.png"           # the current track's cover, as the player reported it


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


SOFT = (165, 162, 152)              # secondary text - brighter than DIM, readable on the tiny panel


def log(*a):
    """One line to the log. Never fails: on Windows the redirected stdout can't encode a Japanese or Cyrillic
    track title, and a failed log line must not stop the screen from updating."""
    line = " ".join([time.strftime("%Y-%m-%d %H:%M:%S")] + [str(x) for x in a]) + "\n"
    try:
        sys.stdout.buffer.write(line.encode("utf-8", "replace"))
        sys.stdout.flush()
    except Exception:
        try:
            print(line.encode("ascii", "replace").decode("ascii"), end="", flush=True)
        except Exception:
            pass
