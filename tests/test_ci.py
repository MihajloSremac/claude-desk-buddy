"""Watching CI after a push, the limit pace ticks, and the backpack for a nearly full context."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy import ci
from buddy.view import pace_at_reset


def run(name, status="completed", conclusion="success"):
    return {"name": name, "status": status, "conclusion": conclusion}


class Pieces(unittest.TestCase):
    def test_where_the_push_ran(self):
        self.assertEqual(ci.push_dir("git push", "/a"), "/a")
        self.assertEqual(ci.push_dir('cd "/srv/x y" && git push', "/a"), "/srv/x y")
        self.assertEqual(ci.push_dir("cd /srv/app && git push origin main", "/a"), "/srv/app")
        self.assertEqual(ci.push_dir("git -C ../other push", "/a"), os.path.join("/a", "../other"))
        self.assertEqual(ci.push_dir("cd sub; git push", "/a"), os.path.join("/a", "sub"))
        if os.name == "nt":                                 # a drive letter, and Git Bash's way of writing one
            self.assertEqual(ci.push_dir('cd "D:/Projects/x y" && git push', "C:/a"), "D:/Projects/x y")
            self.assertEqual(ci.push_dir("cd /d/work/app && git push", "C:/a"), "d:/work/app")

    def test_github_remotes(self):
        self.assertEqual(ci.github_repo("https://github.com/me/app.git"), "me/app")
        self.assertEqual(ci.github_repo("git@github.com:me/app.git"), "me/app")
        self.assertEqual(ci.github_repo("https://github.com/me/app"), "me/app")
        self.assertEqual(ci.github_repo("https://gitlab.com/me/app.git"), "")

    def test_verdict(self):
        self.assertEqual(ci.verdict([], []), ("none", ""))
        self.assertEqual(ci.verdict([run("build"), run("test", "in_progress", None)], []), ("running", ""))
        self.assertEqual(ci.verdict([run("build"), run("lint", conclusion="skipped")], []), ("passed", ""))
        self.assertEqual(ci.verdict([run("build"), run("test", conclusion="failure")], []), ("failed", "test"))
        self.assertEqual(ci.verdict([], [{"context": "ci/x", "state": "pending"}]), ("running", ""))
        self.assertEqual(ci.verdict([], [{"context": "ci/x", "state": "error"}]), ("failed", "ci/x"))


class Watching(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [mock.patch.object(ci, "CI_FILE", Path(self.tmp.name) / "ci.json"),
                        mock.patch.object(ci, "_git", side_effect=lambda d, *a: "https://github.com/me/app.git"
                                          if a[0] == "remote" else "abc1234def")]
        for p in self.patches:
            p.start()
        ci._last_poll[0] = 0.0

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def answers(self, runs):
        return lambda path: {"check_runs": runs} if "check-runs" in path else {"statuses": []}

    def test_a_push_that_fails_then_one_that_passes(self):
        ci.watch_push("git push", "/x", 1000)
        with mock.patch.object(ci, "_api", side_effect=self.answers([run("build", "in_progress", None)])):
            self.assertEqual(ci.ci_status(1005)["kind"], "running")
            self.assertEqual(ci.ci_status(1010)["kind"], "running")          # (not asked again yet)
        with mock.patch.object(ci, "_api", side_effect=self.answers([run("build", conclusion="failure")])):
            r = ci.ci_status(1030)
        self.assertEqual((r["kind"], r["text"]), ("ci_failed", "CI failed"))
        self.assertIn("build", r["detail"])
        self.assertIn("me/app", r["detail"])
        self.assertEqual(ci.ci_status(1030 + ci.FAILED_SECS - 1)["kind"], "ci_failed")
        self.assertIsNone(ci.ci_status(1030 + ci.FAILED_SECS + 1))
        ci.watch_push("git push", "/x", 2000)
        ci._last_poll[0] = 0.0
        with mock.patch.object(ci, "_api", side_effect=self.answers([run("build"), run("test")])):
            r = ci.ci_status(2010)
        self.assertEqual((r["kind"], r["detail"]), ("ci_passed", "2 checks · me/app"))

    def test_no_ci_or_no_access_lets_go_quietly(self):
        ci.watch_push("git push", "/x", 1000)
        with mock.patch.object(ci, "_api", side_effect=self.answers([])):
            self.assertIsNone(ci.ci_status(1010))
            self.assertTrue(ci.CI_FILE.exists())                            # it may still start...
            ci._last_poll[0] = 0.0
            self.assertIsNone(ci.ci_status(1000 + ci.NO_CI_SECS + 10))
        self.assertFalse(ci.CI_FILE.exists())                               # ...but not this late
        ci.watch_push("git push", "/x", 3000)
        ci._last_poll[0] = 0.0
        with mock.patch.object(ci, "_api", side_effect=OSError("HTTP 404")):
            self.assertIsNone(ci.ci_status(3010))
        self.assertFalse(ci.CI_FILE.exists())


class FromTheHook(unittest.TestCase):
    def test_a_push_starts_watching_a_commit_does_not(self):
        sb = helpers.Sandbox()
        try:
            for cmd, watched in (("git commit -m x", False), ("git commit -m x && git push", True)):
                (sb.state / "ci.json").unlink(missing_ok=True)
                sb.hook(hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command": cmd},
                        tool_response={"stdout": "ok"})
                with self.subTest(cmd=cmd):
                    self.assertEqual((sb.state / "ci.json").exists(), watched)
            w = json.loads((sb.state / "ci.json").read_text())
            self.assertEqual(w["dir"], str(helpers.ROOT))
        finally:
            sb.close()


class Pace(unittest.TestCase):
    def test_where_the_limit_is_heading(self):
        h = 3600
        now = 100 * h
        five = lambda left: {"resets_at": now + left}
        self.assertEqual(pace_at_reset(40, five(3 * h), 5 * h, now), 100)        # 40% in 2 of 5 hours
        self.assertEqual(pace_at_reset(30, five(4 * h), 5 * h, now), 150)        # 1 hour in: on track to run out
        self.assertIsNone(pace_at_reset(30, five(4.5 * h), 5 * h, now))          # too early to tell
        self.assertIsNone(pace_at_reset(90, five(0.2 * h), 5 * h, now))          # nearly over: barely moves
        self.assertIsNone(pace_at_reset(None, five(3 * h), 5 * h, now))
        self.assertIsNone(pace_at_reset(40, {}, 5 * h, now))


if __name__ == "__main__":
    unittest.main()
