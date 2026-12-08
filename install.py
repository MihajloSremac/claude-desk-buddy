#!/usr/bin/env python3
"""Install (or remove) the Claude Code desk buddy on this computer.

    python3 install.py              # Linux / macOS (asks whether to start the screen at login)
    py install.py                   # Windows
    python3 install.py --autostart  # or --no-autostart: answer that question up front
    python3 install.py --uninstall

What it changes (and nothing else):
  * ~/.claude/settings.json  - adds hooks that run claude_screen.py, and routes the status line through
                               claude_screen.py, which then runs your previous status line unchanged.
                               A timestamped backup is written next to it first.
  * ~/.claude/claude-screen.json - remembers your previous status line, so --uninstall can restore it.
  * only if you say yes: a per-user login entry that starts the screen updater when you log in.
Re-running is safe: old entries are replaced, never duplicated.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "claude_screen.py"
CLAUDE_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
SETTINGS = CLAUDE_DIR / "settings.json"
CONFIG = CLAUDE_DIR / "claude-screen.json"
MARK = "claude_screen.py"

EVENTS = {                       # event -> matcher (None = no matcher)
    "SessionStart": None,
    "UserPromptSubmit": None,
    "PreToolUse": "*",
    # reactions, counting finished sub-agents, and ending "needs you" once a question or approval is answered
    "PostToolUse": "Bash|Agent|Task|AskUserQuestion|ExitPlanMode|Edit|MultiEdit|Write|NotebookEdit|WebFetch|WebSearch|mcp__.*",
    "PostToolUseFailure": "Bash|Agent|Task|AskUserQuestion|ExitPlanMode|Edit|MultiEdit|Write|NotebookEdit|WebFetch|WebSearch|mcp__.*",
    "SubagentStart": None,           # sub-agents, background ones included: helpers for as long as they work
    "SubagentStop": None,
    "PreCompact": None,              # "tidying up memory"
    "Notification": None,
    "Stop": None,
    "SessionEnd": None,
}


def q(p):
    """Quote a path for a hook command; forward slashes work in bash, cmd and PowerShell alike."""
    return '"' + Path(p).as_posix() + '"'


def load_settings():
    if not SETTINGS.exists():
        return {}
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        sys.exit(f"✗ {SETTINGS} is not valid JSON ({e}); fix it first, nothing was changed.")


def save_settings(cfg):
    CLAUDE_DIR.mkdir(parents=True, exist_ok=True)
    if SETTINGS.exists():
        backup = SETTINGS.with_name(f"settings.json.bak-desk-buddy-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(SETTINGS, backup)
        print(f"  backup: {backup}")
    tmp = SETTINGS.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, SETTINGS)


def strip_ours(hooks):
    """Remove every hook entry that runs claude_screen.py; drop groups/events left empty."""
    for ev in list(hooks):
        groups = []
        for g in hooks[ev]:
            kept = [h for h in g.get("hooks", []) if MARK not in h.get("command", "")]
            if kept:
                groups.append({**g, "hooks": kept})
        if groups:
            hooks[ev] = groups
        else:
            del hooks[ev]


def ensure_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        pass
    print("  Pillow (image library) is missing, installing it for this user…")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "pillow"])
    if r.returncode == 0:
        return True
    print("✗ Could not install Pillow automatically. Install it, then run this again:\n"
          "    Debian/Ubuntu:  sudo apt install python3-pil\n"
          "    Fedora:         sudo dnf install python3-pillow\n"
          "    Windows/macOS:  python -m pip install --user pillow")
    return False


def choose_autostart():
    """Start the updater at login too? From --autostart / --no-autostart, or asked when someone is at the
    keyboard. When nobody can answer (e.g. Claude Code runs this), the current setting is left alone."""
    if "--autostart" in sys.argv:
        want = True
    elif "--no-autostart" in sys.argv:
        want = False
    elif sys.stdin.isatty():
        r = subprocess.run([sys.executable, str(SCRIPT), "autostart"], capture_output=True, text=True)
        current = r.stdout.strip() == "on"
        try:
            ans = input("  Start the screen when you log in, so the napping clock (and weather) shows even\n"
                        f"  before you open Claude Code? [{'Y/n' if current else 'y/N'}] ").strip().lower()
        except EOFError:
            ans = ""
        want = current if not ans else ans.startswith("y")
    else:
        print("  autostart: unchanged (run with --autostart to start the screen when you log in)")
        return
    subprocess.run([sys.executable, str(SCRIPT), "autostart", "on" if want else "off"], capture_output=True)
    print("  autostart: on, the screen starts when you log in" if want
          else "  autostart: off, the screen starts with your first Claude Code session")


MEDIA_PKGS = ["winrt-runtime", "winrt-Windows.Foundation", "winrt-Windows.Foundation.Collections",
              "winrt-Windows.Media.Control", "winrt-Windows.Storage.Streams"]


def ensure_media():
    """Optional: on Windows, the small package that reads what's playing (for the now-playing card).
    Linux uses playerctl if it's installed. Failing here never stops the install."""
    if os.name != "nt":
        if shutil.which("playerctl") is None:
            print("  now playing: install playerctl to show the song you're listening to (optional)")
        return
    try:
        import winrt.windows.media.control  # noqa: F401
        return
    except ImportError:
        pass
    print("  now playing: installing the Windows media package for this user…")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--quiet", *MEDIA_PKGS])
    if r.returncode != 0:
        print("  now playing: skipped (couldn't install it); everything else works")


def install():
    if sys.version_info < (3, 8):
        sys.exit("✗ Python 3.8 or newer is needed.")
    print("Installing the Claude desk buddy")
    if not ensure_pillow():
        sys.exit(1)
    ensure_media()
    py = q(sys.executable)
    cmd = f"{py} {q(SCRIPT)}"

    cfg = load_settings()
    hooks = cfg.setdefault("hooks", {})
    strip_ours(hooks)
    for ev, matcher in EVENTS.items():
        group = {"hooks": [{"type": "command", "command": f"{cmd} hook", "timeout": 5}]}
        if matcher:
            group = {"matcher": matcher, **group}
        hooks.setdefault(ev, []).append(group)
    print(f"  hooks: {', '.join(EVENTS)}")

    sl = cfg.get("statusLine") or {}
    extra = json.loads(CONFIG.read_text(encoding="utf-8-sig")) if CONFIG.exists() else {}
    if MARK not in sl.get("command", ""):
        extra["statusline_original"] = sl or None
        extra["statusline_next"] = sl.get("command") if sl.get("type") == "command" else None
        print("  status line: wrapped your existing one" if extra["statusline_next"]
              else "  status line: added a small default (model · 5h · 7d · ctx)")
    else:
        print("  status line: already wrapped")
    cfg["statusLine"] = {"type": "command", "command": f"{cmd} statusline", "padding": sl.get("padding", 0)}
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(extra, indent=2) + "\n", encoding="utf-8")
    save_settings(cfg)

    print("  looking for the screen on your network…")
    subprocess.run([sys.executable, str(SCRIPT), "find"])
    subprocess.run([sys.executable, str(SCRIPT), "on"], capture_output=True)   # clears an old `off`, starts the updater
    choose_autostart()
    print("\n✓ Done. Start a new Claude Code session; the screen wakes up on its own.\n"
          f"  Turn it off/on: {sys.executable} {SCRIPT.as_posix()} off|on")


def uninstall():
    print("Removing the Claude desk buddy")
    subprocess.run([sys.executable, str(SCRIPT), "off"], capture_output=True)
    subprocess.run([sys.executable, str(SCRIPT), "autostart", "off"], capture_output=True)
    cfg = load_settings()
    strip_ours(cfg.get("hooks", {}))
    if not cfg.get("hooks"):
        cfg.pop("hooks", None)
    extra = json.loads(CONFIG.read_text(encoding="utf-8-sig")) if CONFIG.exists() else {}
    if MARK in (cfg.get("statusLine") or {}).get("command", ""):
        if extra.get("statusline_original"):
            cfg["statusLine"] = extra["statusline_original"]
            print("  status line: restored your previous one")
        else:
            cfg.pop("statusLine", None)
            print("  status line: removed")
    save_settings(cfg)
    CONFIG.unlink(missing_ok=True)
    print("✓ Removed. (The screen keeps its last picture; pick another theme in its web page if you like.)")


if __name__ == "__main__":
    uninstall() if "--uninstall" in sys.argv else install()
