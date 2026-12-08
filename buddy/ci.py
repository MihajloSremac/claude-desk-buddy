"""After Claude pushes, watch that commit's CI on GitHub and say how it went.

The hook only notes where the push happened (watch_push: no network, hooks stay instant). The updater then asks
GitHub every POLL_SECS about the commit's check runs and statuses (ci_status) until they finish, and the result
becomes a reaction: "CI passed!" or "CI failed". Repositories without CI are dropped quietly.

GitHub access, in this order: the `gh` command (`gh auth login` once: works for private repositories), a token in
GH_TOKEN / GITHUB_TOKEN, or no login at all (public repositories only)."""

import json
import os
import re
import subprocess
import urllib.error
import urllib.request

from buddy.config import STATE_DIR, _load, _write_json, log

CI_FILE = STATE_DIR / "ci.json"
POLL_SECS, POLL_SECS_ANON = 20, 60     # without a login GitHub allows 60 requests an hour: ask less often
GIVE_UP_SECS = 45 * 60          # nobody's CI should take longer; stop asking
NO_CI_SECS = 4 * 60             # no checks at all by then: this repository has no CI
PASSED_SECS, FAILED_SECS = 12, 60
BAD = ("failure", "timed_out", "cancelled", "action_required", "startup_failure", "error")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def push_dir(cmd, cwd):
    """Where a push command ran: `cd <dir> && git push`, `git -C <dir> push`, or the session's folder."""
    m = (re.match(r"""\s*cd\s+(?:"([^"]+)"|'([^']+)'|([^\s;&|]+))\s*(?:&&|;|\n)""", cmd)
         or re.search(r"""\bgit\s+-C\s+(?:"([^"]+)"|'([^']+)'|(\S+))""", cmd))
    if not m:
        return cwd
    d = os.path.expanduser(next(g for g in m.groups() if g))
    if os.name == "nt":                                   # Git Bash writes D:\\work as /d/work
        d = re.sub(r"^/([a-zA-Z])(?=/|$)", lambda g: g.group(1) + ":", d)
    return d if os.path.isabs(d) else os.path.join(cwd, d)


def watch_push(cmd, cwd, now):
    """Called by the hook after a successful push."""
    _write_json(CI_FILE, {"dir": push_dir(cmd, cwd or "."), "pushed": now})


def _git(d, *args):
    out = subprocess.run(["git", "-C", d, *args], capture_output=True, encoding="utf-8", errors="replace", timeout=10,
                         creationflags=NO_WINDOW)
    return out.stdout.strip() if out.returncode == 0 else ""


def github_repo(url):
    """'owner/name' for a GitHub remote URL (https or ssh), else ''."""
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url or "")
    return m.group(1) if m else ""


def gh_path():
    """The gh command: on the PATH, or where its installers put it (gh installed after the updater started is not
    on the PATH it inherited)."""
    import shutil
    found = shutil.which("gh")
    if found:
        return found
    for d in (os.environ.get("ProgramFiles", r"C:\Program Files") + r"\GitHub CLI",
              os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Links"), "/opt/homebrew/bin", "/usr/local/bin"):
        for name in ("gh.exe", "gh"):
            if os.path.isfile(os.path.join(d, name)):
                return os.path.join(d, name)
    return "gh"


def _api(path):
    """GET a GitHub API path → parsed JSON. Raises on errors (no access, network)."""
    try:
        out = subprocess.run([gh_path(), "api", path], capture_output=True, encoding="utf-8", errors="replace",
                             timeout=15, creationflags=NO_WINDOW)
        if out.returncode == 0:
            return json.loads(out.stdout)
        if "gh auth login" not in (out.stderr or ""):
            raise OSError((out.stderr or "gh failed").strip()[:120])
    except FileNotFoundError:
        pass
    _anon[0] = not (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))   # no gh (or not logged in): HTTPS
    req = urllib.request.Request("https://api.github.com/" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "claude-desk-buddy"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def verdict(runs, statuses):
    """('running' | 'passed' | 'failed' | 'none', name of the first failing check) from the GitHub answers."""
    checks = [(r.get("name", "?"), r.get("status"), r.get("conclusion")) for r in runs]
    checks += [(s.get("context", "?"), "completed" if s.get("state") != "pending" else "pending", s.get("state"))
               for s in statuses]
    if not checks:
        return "none", ""
    failed = next((n for n, st, c in checks if st == "completed" and c in BAD), "")
    if any(st != "completed" for _, st, _ in checks):
        return "running", failed
    return ("failed" if failed else "passed"), failed


_last_poll, _anon = [0.0], [False]


def ci_status(now):
    """None; {"kind": "running", ...} while the checks run; or, once they're done, a reaction for a while."""
    w = _load(CI_FILE)
    if not w:
        return None
    if w.get("done"):
        failed = w["result"] == "failed"
        if now - w["done"] >= (FAILED_SECS if failed else PASSED_SECS):
            return None
        if failed:
            return {"kind": "ci_failed", "text": "CI failed", "detail": f"{w.get('failed') or 'a check'} · {w['repo']}",
                    "ts": w["done"], "secs": FAILED_SECS}
        return {"kind": "ci_passed", "text": "CI passed!", "detail": f"{w.get('checks', 0)} checks · {w['repo']}",
                "ts": w["done"], "secs": PASSED_SECS}
    if now - w.get("pushed", 0) > GIVE_UP_SECS:
        CI_FILE.unlink(missing_ok=True)
        return None
    if now - _last_poll[0] >= (POLL_SECS_ANON if _anon[0] else POLL_SECS):
        _last_poll[0] = now
        try:
            _poll(w, now)
        except (OSError, ValueError, subprocess.SubprocessError, urllib.error.URLError) as e:
            log("ci: can't check", w.get("repo") or w.get("dir"), f"({e})")
            CI_FILE.unlink(missing_ok=True)       # no access (private without gh?) or offline: let it go
            return None
        if not CI_FILE.exists():
            return None
        if w.get("done"):
            return ci_status(now)                  # just finished: say how it went
    if w.get("seen"):
        return {"kind": "running", "repo": w["repo"], "since": w["pushed"]}
    return None


def _poll(w, now):
    if not w.get("repo"):
        repo = github_repo(_git(w["dir"], "remote", "get-url", "origin"))
        sha = _git(w["dir"], "rev-parse", "HEAD")
        if not repo or not sha:
            CI_FILE.unlink(missing_ok=True)       # not a GitHub repository
            return
        w.update(repo=repo, sha=sha)
    runs = _api(f"repos/{w['repo']}/commits/{w['sha']}/check-runs?per_page=100").get("check_runs") or []
    statuses = _api(f"repos/{w['repo']}/commits/{w['sha']}/status").get("statuses") or []
    state, failed = verdict(runs, statuses)
    if state == "none":
        if now - w["pushed"] > NO_CI_SECS:
            CI_FILE.unlink(missing_ok=True)       # this repository has no CI
            return
    elif state == "running":
        if not w.get("seen"):
            log("ci: watching", w["repo"], w["sha"][:7])
        w["seen"] = True
    else:
        w.update(done=now, result=state, failed=failed, checks=len(runs) + len(statuses))
        log("ci:", w["repo"], w["sha"][:7], state, failed)
    _write_json(CI_FILE, w)


def running_text(ci, now):
    m = int((now - ci["since"]) // 60)
    return f"CI running {m}m · {ci['repo']}" if m else f"CI running · {ci['repo']}"
