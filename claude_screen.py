#!/usr/bin/env python3
"""Claude Code desk buddy for a GeekMagic SmallTV-Ultra: the entry point.

Hooks, the status line, the updater and login autostart all run this file; the code lives in the `buddy`
package next to it (start with buddy/cli.py, and the map in CLAUDE.md). `claude_screen.py` with no
arguments lists the commands.
"""
import sys

try:
    from buddy.cli import main
except Exception:
    if sys.argv[1:2] == ["hook"]:      # a hook must never disturb Claude Code, even if the code is mid-edit
        sys.exit(0)
    raise

if __name__ == "__main__":
    main()
