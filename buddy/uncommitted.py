"""Work that isn't on the remote yet, in the project Claude is working in: commits that were never pushed, and
changes that were never committed. After a couple of hours a pile of papers grows next to the mascot, so it gets
pushed before something happens to this computer.

"A couple of hours" counts from the oldest such work: the oldest unpushed commit, or the earliest last-modified
time among uncommitted files (a project last pushed a week ago and edited five minutes ago is fine). Untracked
files count only if they appeared after the last commit, so old strays don't keep a pile there for good.
Repositories without a remote have nowhere to push: they're left alone."""

import os
import subprocess
import time

PILE_SECS = 2 * 3600            # not on the remote for two hours: the pile appears
CHECK_SECS = 120                # git is asked at most this often per project
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_cache = {}                     # project dir → (checked at, answer)


def _git(d, *args):
    # --no-optional-locks: `git status` would otherwise lock the index now and then, and your own git commands fail
    out = subprocess.run(["git", "--no-optional-locks", "-C", d, *args], capture_output=True, encoding="utf-8",
                         errors="replace", timeout=10, creationflags=NO_WINDOW)
    if out.returncode != 0:
        raise OSError(out.stderr.strip()[:100])
    return out.stdout


def check(d):
    """{"files": uncommitted, "commits": unpushed, "since": the oldest of either (epoch s)} for the repository
    at d; None if everything is pushed, or it's not a repository (or has no remote)."""
    try:
        top = _git(d, "rev-parse", "--show-toplevel").strip()
        if not _git(top, "remote").strip():
            return None                             # nowhere to push
        status = _git(top, "status", "--porcelain", "-z", "--untracked-files=all")
        last = _git(top, "log", "-1", "--format=%ct").strip()
        unpushed = [float(t) for t in _git(top, "log", "HEAD", "--not", "--remotes", "--format=%ct").split()
                    if t.isdigit()]                 # commits on no remote branch (new branches included)
    except (OSError, subprocess.SubprocessError):
        return None
    last_commit = float(last) if last.isdigit() else 0.0
    entries, files, oldest = status.split("\0"), 0, None
    k = 0
    while k < len(entries):
        e = entries[k]
        k += 1
        if len(e) < 4:
            continue
        code, path = e[:2], e[3:]
        if code[0] in "RC":
            k += 1                                  # renames carry the old name as the next entry
        try:
            mtime = os.path.getmtime(os.path.join(top, path))
        except OSError:
            mtime = None                            # deleted: no file to ask, it still counts
        if code == "??" and (mtime is None or mtime < last_commit):
            continue                                # an old stray, not new work
        files += 1
        if mtime is not None and (oldest is None or mtime < oldest):
            oldest = mtime
    if unpushed:
        oldest = min([min(unpushed)] + ([oldest] if oldest is not None else []))
    if not files and not unpushed:
        return None
    return {"files": files, "commits": len(unpushed), "since": oldest if oldest is not None else time.time()}


def uncommitted(d, now):
    """check(d), asked of git at most every CHECK_SECS."""
    if not d:
        return None
    at, ans = _cache.get(d, (0.0, None))
    if now - at >= CHECK_SECS:
        ans = check(d)
        _cache[d] = (now, ans)
    return ans


def pile_size(u):
    n = u["files"] + u["commits"]
    return 1 if n <= 3 else 2 if n <= 10 else 3


def pile_text(u):
    """'3 commits not pushed', '2 files not committed', or both."""
    parts = []
    if u["commits"]:
        parts.append(f"{u['commits']} commit{'s' * (u['commits'] != 1)} not pushed")
    if u["files"]:
        parts.append(f"{u['files']} file{'s' * (u['files'] != 1)} not committed")
    return " · ".join(parts)


def age_text(secs):
    h, m = divmod(int(secs) // 60, 60)
    return f"{h}h{m:02d}" if h else f"{m}m"
