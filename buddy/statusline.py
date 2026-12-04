"""The status line wrapper: saves a copy of the status JSON (limits!), then runs your own status line."""

import json
import os
import shutil
import subprocess
import sys

from buddy.config import CONFIG, STATE_DIR, STATUS, _load


def statusline():
    """Save the status line JSON for the screen, then hand it to the user's own status line (if any)."""
    data = sys.stdin.buffer.read()
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = STATUS.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, STATUS)
    except OSError:
        pass
    nxt = _load(CONFIG).get("statusline_next")
    if nxt:
        bash = shutil.which("bash")
        cmd = [bash, "-c", nxt] if (os.name == "nt" and bash) else nxt
        r = subprocess.run(cmd, input=data, shell=isinstance(cmd, str), capture_output=True)
        sys.stdout.buffer.write(r.stdout)
        return
    # no status line of their own: a small default
    try:
        st = json.loads(data)
    except ValueError:
        return
    rl = st.get("rate_limits") or {}
    parts = [(st.get("model") or {}).get("display_name", "Claude")]
    for label, k in (("5h", "five_hour"), ("7d", "seven_day")):
        p = (rl.get(k) or {}).get("used_percentage")
        if p is not None:
            parts.append(f"{label} {round(p)}%")
    c = (st.get("context_window") or {}).get("used_percentage")
    if c is not None:
        parts.append(f"ctx {round(c)}%")
    print(" · ".join(parts))
