"""Optional start at login (Windows Run key, macOS LaunchAgent, Linux XDG autostart)."""

import os
import sys
from pathlib import Path

from buddy.config import ENTRY

# Off by default: normally the SessionStart hook starts the updater. Turned on, the computer starts it
# at login too, so the napping clock shows up before you open Claude Code. Per user, no admin rights.

AUTOSTART_NAME = "ClaudeDeskBuddy"


def _autostart_cmd():
    exe = Path(sys.executable)
    if os.name == "nt" and exe.with_name("pythonw.exe").exists():
        exe = exe.with_name("pythonw.exe")                 # no console window at login
    return [str(exe), str(ENTRY), "start"]


def _autostart_paths():
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "LaunchAgents" / "com.claude-desk-buddy.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")) / "autostart" / "claude-desk-buddy.desktop"


def autostart(enable=None):
    """Turn login autostart on/off (enable=True/False) or just report it (None). Returns the new state."""
    cmd = _autostart_cmd()
    if os.name == "nt":
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                             winreg.KEY_READ | winreg.KEY_SET_VALUE)
        with key:
            if enable:
                winreg.SetValueEx(key, AUTOSTART_NAME, 0, winreg.REG_SZ, " ".join(f'"{c}"' for c in cmd))
            elif enable is False:
                try:
                    winreg.DeleteValue(key, AUTOSTART_NAME)
                except FileNotFoundError:
                    pass
            try:
                winreg.QueryValueEx(key, AUTOSTART_NAME)
                return True
            except FileNotFoundError:
                return False
    path = _autostart_paths()
    if enable:
        path.parent.mkdir(parents=True, exist_ok=True)
        if sys.platform == "darwin":
            args = "".join(f"<string>{c}</string>" for c in cmd)
            path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>'
                            f"<key>Label</key><string>com.claude-desk-buddy</string><key>ProgramArguments</key><array>{args}</array>"
                            "<key>RunAtLoad</key><true/></dict></plist>\n")
        else:
            path.write_text("[Desktop Entry]\nType=Application\nName=Claude desk buddy\n"
                            "Exec=" + " ".join(f'"{c}"' for c in cmd) + "\nNoDisplay=true\nX-GNOME-Autostart-enabled=true\n")
    elif enable is False:
        path.unlink(missing_ok=True)
    return path.exists()
