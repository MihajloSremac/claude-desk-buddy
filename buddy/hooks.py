"""The hook side: Claude Code calls `claude_screen.py hook` on every event; this records what each
session is doing (one small JSON file per session) and never blocks or fails loudly."""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from buddy.config import AGENTS, LAST_SEEN, SESSION_STATUS, SESSIONS, STATE_DIR, _load, _write_json, safe_name, shorten
from buddy.process import ensure_daemon


def _short(s, n=60):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def describe_tool(name, inp):
    """(state, headline, detail) for a tool call."""
    inp = inp or {}
    base = lambda p: os.path.basename(str(p or "").rstrip("/")) or "?"
    if name == "Bash":
        return "working", "Running a command", _short(inp.get("description") or inp.get("command"))
    if name in ("Edit", "MultiEdit", "Write", "NotebookEdit"):
        p = inp.get("file_path") or inp.get("notebook_path")
        return "working", ("Writing " if name == "Write" else "Editing ") + base(p), _short(os.path.dirname(str(p or "")))
    if name == "Read":
        return "working", "Reading " + base(inp.get("file_path")), _short(os.path.dirname(str(inp.get("file_path") or "")))
    if name in ("Grep", "Glob"):
        return "working", "Searching code", _short(inp.get("pattern"))
    if name == "WebSearch":
        return "working", "Searching the web", _short(inp.get("query"))
    if name == "WebFetch":
        return "working", "Reading a web page", _short(urllib.parse.urlparse(str(inp.get("url", ""))).netloc)
    if name in ("Agent", "Task"):
        return "working", "Delegating to an agent", _short(inp.get("description"))
    if name == "Skill":
        return "working", "Using a skill", _short(inp.get("skill"))
    if name == "AskUserQuestion":
        qs = inp.get("questions") or [{}]
        return "needs_you", "Has a question for you", _short(qs[0].get("question"))
    if name == "ExitPlanMode":
        return "needs_you", "Plan ready for review", ""
    if name.startswith("mcp__"):
        parts = name.split("__")
        return "working", "Using " + _short(parts[1].replace("claude_ai_", "").replace("_", " "), 24), _short(parts[-1])
    return "working", "Using " + name, ""


REACTION_SECS = 8
WEATHER_REACTION_SECS = 30              # "It's raining!" stays a little longer


def _session_path(sid):
    return SESSIONS / f"{safe_name(sid)}.json"


def _agent_path(session_path, agent_id):
    """A sub-agent's own file. Agents run side by side, so each writes its own: one shared file would lose updates."""
    return AGENTS / f"{session_path.stem}~{safe_name(agent_id, 'agent')}.json"


def _agent_event(kind, ev, path, now):
    """SubagentStart / SubagentStop, and a sub-agent's own tool calls. True if handled here (the session's own
    state is left alone: background agents carry on after Claude's turn has ended)."""
    agent = ev.get("agent_id")
    if not agent:
        return False
    f = _agent_path(path, agent)
    if kind == "SubagentStart":
        _write_json(f, {"type": ev.get("agent_type", ""), "headline": "", "detail": "", "tool": "", "since": now})
        return True
    if kind == "SubagentStop":
        f.unlink(missing_ok=True)
        return True
    if not f.exists():                  # (SubagentStart isn't registered yet: the session's file it is, as before)
        return False
    if kind == "PreToolUse":
        state, head, detail = describe_tool(ev.get("tool_name", ""), ev.get("tool_input"))
        if state == "working":
            rec = _load(f)
            rec.update(headline=head, detail=detail, tool=ev.get("tool_name", ""), ts=now)
            _write_json(f, rec)
            return True
        return False                    # (something for you: that's the session's business)
    if kind in ("PostToolUse", "PostToolUseFailure"):
        try:
            os.utime(f)                 # still at it
        except OSError:
            pass
    return False


def git_re(verbs):
    """Finds `git commit`, `git -C dir push`...: the verb as git's own command, not any word after "git"
    (`git stash push`, `git log --grep=push`, a file called push.py)."""
    arg = r"""(?:"[^"]*"|'[^']*'|[^\s"';&|]+)"""
    return re.compile(r"\bgit(?:\.exe)?(?:\s+(?:-[Cc]\s+" + arg + r"|--?[\w-]+(?:=" + arg + r")?))*\s+(" + verbs
                      + r")(?![\w.\-/])")


GIT_RE, PUSH_RE = git_re("commit|push"), git_re("push")


def reaction_for(ev, failed, fails=0, rough=False):
    """A short celebratory / embarrassed moment for notable Bash results, else None.
    fails = failed commands in a row before this one; rough = this turn already hit 3 in a row."""
    if ev.get("tool_name") != "Bash" or ev.get("is_interrupt"):
        return None
    inp = ev.get("tool_input") or {}
    cmd = str(inp.get("command") or "")
    now = time.time()
    detail = _short(inp.get("description") or cmd)
    if failed:
        if fails + 1 >= 3:
            return {"kind": "tableflip", "text": f"{fails + 1} fails in a row!", "detail": detail, "ts": now}
        return {"kind": "bug", "text": "Oops, that failed", "detail": detail, "ts": now}
    resp = ev.get("tool_response")
    out = json.dumps(resp).lower() if resp is not None else ""
    if "\"interrupted\": true" in out:
        return None
    if TEST_RE.search(cmd):
        if re.search(r"\b[1-9]\d* (?:failed|failing|errors?)\b|\bfail(?:ed|ures?)?:(?!\s*0\b)", out):
            return None                                      # exit 0, but something still failed
        if rough:
            return {"kind": "comeback", "text": "Finally, tests pass!", "detail": detail, "ts": now}
        return {"kind": "passed", "text": "Tests passed!", "detail": detail, "ts": now}
    m = re.search(r"\bgh\s+pr\s+(create|merge)\b", cmd)
    if m:
        if any(bad in out for bad in ("error", "failed", "not mergeable")):
            return None
        if m.group(1) == "merge" and friday_afternoon(now):
            return {"kind": "friday", "text": "Merged on a Friday?!", "detail": detail, "ts": now}
        return {"kind": "party", "text": "PR opened!" if m.group(1) == "create" else "PR merged!", "detail": detail, "ts": now}
    m = GIT_RE.search(cmd)
    if not m:
        return None
    if any(bad in out for bad in ("nothing to commit", "fatal:", "error:", "rejected")):
        return None
    if m.group(1) == "push" and friday_afternoon(now):
        return {"kind": "friday", "text": "Pushed on a Friday?!", "detail": detail, "ts": now}
    text = "Committed!" if m.group(1) == "commit" else "Pushed!"
    return {"kind": "party", "text": text, "detail": detail, "ts": now}


def friday_afternoon(now):
    lt = time.localtime(now)
    return lt.tm_wday == 4 and lt.tm_hour >= 16


TEST_RE = re.compile(r"(?:^|[;&|(]|\bthen\b|\bdo\b)\s*(?:\w+=\S*\s+)*"            # a command start, maybe FOO=1 …
                     r"(?:(?:npx|bunx|uv\s+run|poetry\s+run|pipenv\s+run|pdm\s+run|hatch\s+run)\s+)?"
                     r"(?:pytest|py\.test|jest|vitest|mocha|rspec|phpunit|ctest|tox|nox"
                     r"|(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test\w*|(?:go|cargo|dotnet|mvn|gradle|\./gradlew|mix|deno)\s+test"
                     r"|make\s+(?:test|check)|python3?\s+-m\s+(?:pytest|unittest))\b")
STREAK = STATE_DIR / "streak.json"
REST_SECS = 15 * 60                     # a break this long resets the "tired" clock


def fmt_dur(secs):
    """42s, 6m 12s, 1h 05m."""
    s = int(secs)
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m {s % 60:02d}s"
    return f"{s // 3600}h {s % 3600 // 60:02d}m"


def _touch_streak(now):
    """Continuous-work clock shared by all sessions: restarts after a REST_SECS gap."""
    st = _load(STREAK)
    if now - st.get("last", 0) > REST_SECS:
        st["start"] = now
    st["last"] = now
    _write_json(STREAK, st)


def _tool_label(name):
    if name.startswith("mcp__"):
        return name.split("__")[1].replace("claude_ai_", "").replace("_", " ")[:10]
    return {"MultiEdit": "Edit", "NotebookEdit": "Edit", "Task": "Agent", "AskUserQuestion": "Ask",
            "ExitPlanMode": "Plan", "WebSearch": "Web", "WebFetch": "Web"}.get(name, name[:10])


def _last_assistant_text(ev):
    """Claude's final message for this turn: from the hook input if present, else the transcript's tail."""
    text = ev.get("last_assistant_message")
    if isinstance(text, str) and text.strip():
        return text
    path = ev.get("transcript_path")
    if not path:
        return ""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 400_000))
            lines = fh.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        if '"assistant"' not in line:
            continue
        try:
            msg = json.loads(line).get("message") or {}
        except ValueError:
            continue
        texts = [c.get("text", "") for c in msg.get("content") or [] if isinstance(c, dict) and c.get("type") == "text"]
        if any(t.strip() for t in texts):
            return "\n".join(texts)
    return ""


def done_summary(ev):
    """First sentence of Claude's final message, without markdown - what the turn achieved."""
    t = _last_assistant_text(ev)
    t = re.sub(r"```.*?```", " ", t, flags=re.S)                 # code blocks
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)                # [text](url) -> text
    t = re.sub(r"\*\*|__|`|\|", "", t)                             # bold, code, tables (keeps file_names)
    t = re.sub(r"(?m)^\s*>\s?", "", t)                             # quotes
    lines = [re.sub(r"^\s*(?:[-+]|\d+\.)\s+", "", ln).strip() for ln in t.splitlines()
             if not ln.lstrip().startswith("#")]                  # skip headings
    words = " ".join(ln for ln in lines if ln)
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", words):          # "Yes." alone says nothing: keep going
        out = (out + " " + sentence).strip()
        if len(out) >= 12:
            break
    out = re.sub(r"^(?:done|yes|yep|right|ok(?:ay)?|sure|got it|great|perfect|all set)[.!,:]\s+(?=\S)", "", out, flags=re.I)
    if out.strip(" .!").lower() in ("", "done", "all done"):
        return ""                                                # caller falls back to "Your turn"
    return shorten(out[:1].upper() + out[1:], 34)


def newest_agent_tool(session_path, since):
    """The tool a sub-agent of this session started after `since` (the latest one), or ''."""
    best, tool = since, ""
    for f in AGENTS.glob(f"{session_path.stem}~*.json"):
        rec = _load(f)
        if rec.get("ts", 0) > best and rec.get("tool"):
            best, tool = rec["ts"], rec["tool"]
    return tool


def hook():
    try:
        ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))    # (not the console's code page)
    except Exception:
        return
    kind = ev.get("hook_event_name", "")
    if kind in ("SessionStart", "UserPromptSubmit"):
        ensure_daemon()
    path = _session_path(ev.get("session_id"))
    if kind == "SessionEnd":
        path.unlink(missing_ok=True)
        (SESSION_STATUS / path.name).unlink(missing_ok=True)
        for f in AGENTS.glob(f"{path.stem}~*.json"):
            f.unlink(missing_ok=True)
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        LAST_SEEN.write_text(str(time.time()))
        return
    now = time.time()
    if kind not in ("Notification", "SubagentStop"):      # waiting on you isn't work
        _touch_streak(now)
    if _agent_event(kind, ev, path, now):
        return
    if kind in ("SubagentStart", "SubagentStop"):
        return
    rec = _load(path)
    if kind in ("PostToolUse", "PostToolUseFailure"):
        tool, failed = ev.get("tool_name", ""), kind == "PostToolUseFailure"
        before = json.dumps(rec)
        if rec.get("state") == "needs_you" and tool == rec.get("waiting_on"):     # you answered: back to work
            back = rec.pop("before", None) if rec.get("waiting_agent") else None   # (a sub-agent's question)
            rec.update(back or {"state": "thinking", "headline": "Thinking…", "detail": "", "tool": "", "ts": now})
            rec["ts"] = now
            for k in ("waiting_on", "waiting_agent", "before"):
                rec.pop(k, None)
        if tool in ("Agent", "Task"):                       # a sub-agent finished
            rec["agents"] = max(0, rec.get("agents", 0) - 1)
        elif tool == "Bash":
            r = reaction_for(ev, failed, rec.get("fails", 0), rec.get("rough", False))
            if r:                       # keep the state; just add the moment
                rec["reaction"] = r
                if r["kind"] == "comeback":
                    rec["rough"] = False
                cmd = str((ev.get("tool_input") or {}).get("command") or "")
                if r["kind"] in ("party", "friday") and PUSH_RE.search(cmd):
                    from buddy.ci import watch_push     # the updater follows that commit's CI from here
                    watch_push(cmd, ev.get("cwd"), now)
            if tool == "Bash" and not ev.get("is_interrupt"):
                rec["fails"] = rec.get("fails", 0) + 1 if failed else 0
                if rec["fails"] >= 3:
                    rec["rough"] = True
        rec.setdefault("started", now)
        if json.dumps(rec) != before:       # (nothing to say: don't write over a parallel tool's update)
            _write_json(path, rec)
        return
    if kind == "PreToolUse":
        tool = ev.get("tool_name", "")
        state, head, detail = describe_tool(tool, ev.get("tool_input"))
        trail = rec.get("trail") or []
        if not trail or trail[-1] != _tool_label(tool):
            rec["trail"] = (trail + [_tool_label(tool)])[-4:]
        if tool in ("Agent", "Task"):
            rec["agents"] = min(9, rec.get("agents", 0) + 1)
    elif kind == "UserPromptSubmit":
        state, head, detail = "thinking", "Thinking…", ""
        rec.update({"turn_start": now, "trail": [], "agents": 0, "fails": 0, "rough": False})
    elif kind == "PreCompact":
        rec["compact_trigger"] = ev.get("trigger", "auto")
        state, head, detail = "compacting", "Tidying up memory…", "compacting the conversation"
    elif kind == "Notification":
        nt = ev.get("notification_type", "")
        if nt == "idle_prompt":
            return  # Stop already covers this
        state, head, detail = "needs_you", "Needs your approval" if nt == "permission_prompt" else "Needs you", _short(ev.get("message"))
    elif kind == "Stop":
        took = now - rec.get("turn_start", now)
        state, head, detail = "done", f"Done in {fmt_dur(took)}" if took >= 10 else "Done", done_summary(ev) or "Your turn"
        rec.pop("turn_start", None)
        rec["agents"] = 0
    elif kind == "SessionStart" and ev.get("source") == "compact":
        if rec.pop("compact_trigger", "auto") == "manual":     # /compact: your turn again
            state, head, detail = "done", "Memory tidied", "Conversation compacted"
        else:                                                   # mid-task: Claude carries on
            state, head, detail = "thinking", "Thinking…", ""
    elif kind == "SessionStart":
        state, head, detail = "done", "Ready", "New session"
    else:
        return
    if state == "needs_you":                       # which tool it's about, to tell when you've answered
        if rec.get("state") != "needs_you":
            rec["before"] = {k: rec.get(k) for k in ("state", "headline", "detail", "tool")}
        agent = newest_agent_tool(path, rec.get("ts", 0))
        if kind == "PreToolUse":
            rec["waiting_on"], rec["waiting_agent"] = ev.get("tool_name", ""), bool(ev.get("agent_id"))
        elif agent:                                # asked on behalf of a sub-agent at work
            rec["waiting_on"], rec["waiting_agent"] = agent, True
        else:
            rec["waiting_on"] = rec.get("tool") or rec.get("waiting_on", "")
    else:
        for k in ("waiting_on", "waiting_agent", "before"):
            rec.pop(k, None)
    if ev.get("transcript_path"):
        rec["transcript"] = ev["transcript_path"]      # (where the updater sees you pressing Esc)
    cwd = ev.get("cwd") or ""
    rec.update({"state": state, "headline": head, "detail": detail, "project": os.path.basename(cwd.rstrip("/")),
                "cwd": cwd,
                "tool": ev.get("tool_name", "") if kind == "PreToolUse" else "", "ts": now})
    rec.setdefault("started", now)
    _write_json(path, rec)
