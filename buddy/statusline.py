"""The status line wrapper: saves a copy of the status JSON (limits!), then runs your own status line."""

import json
import os
import shutil
import subprocess
import sys

from buddy.config import CONFIG, SESSION_STATUS, STATUS, _load, _write_file, safe_name


def keep_limits(data, before):
    """The status JSON to save. A new session (or one just past a reset) reports no limits until its first reply:
    keep the last ones known, or the bars would go blank (they're the account's, not the session's)."""
    try:
        st = json.loads(data)
        old, new = before.get("rate_limits") or {}, st.get("rate_limits") or {}
        missing = {k: v for k, v in old.items() if v and not new.get(k)}
        if not missing:
            return data
        st["rate_limits"] = {**new, **missing}
        return json.dumps(st).encode("ascii")
    except (ValueError, AttributeError, TypeError):
        return data


def statusline():
    """Save the status line JSON for the screen, then hand it to the user's own status line (if any)."""
    data = sys.stdin.buffer.read()
    try:
        _write_file(STATUS, keep_limits(data, _load(STATUS)))      # the limits: the account's, shared
        sid = json.loads(data).get("session_id")
        if sid:                                                     # the model and context: this session's own
            _write_file(SESSION_STATUS / f"{safe_name(sid)}.json", data)
    except (OSError, ValueError, AttributeError):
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
    sys.stdout.buffer.write((" · ".join(parts) + "\n").encode("utf-8"))      # (Claude Code reads UTF-8)
