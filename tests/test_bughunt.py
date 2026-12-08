"""One test per bug found by going looking for them: text encodings, lost writes, "needs you" that stayed, things
celebrated that weren't, crashes."""
import json
import threading
import unittest

from helpers import Sandbox

from buddy.config import _load, _write_json
from buddy.hooks import GIT_RE, PUSH_RE, reaction_for
from buddy.outside import clean_track
from buddy.statusline import keep_limits
from buddy.view import fmt_left


class Commands(unittest.TestCase):
    def test_only_git_s_own_commit_and_push(self):
        for cmd in ("git push", "git -C ../x push origin main", "cd a && git commit -m 'x'", "git -c a.b=c commit",
                    "git add . && git commit -q -m x && git push -q 2>&1", "git.exe push"):
            self.assertTrue(GIT_RE.search(cmd), cmd)
        for cmd in ("git stash push -q -- themes", "git log --grep=push", "git diff push.py", "git checkout fix-push",
                    "git config push.default simple", "git show HEAD:commit.txt", "git help commit"):
            self.assertFalse(GIT_RE.search(cmd), cmd)
        self.assertFalse(PUSH_RE.search("git commit -m 'before the push'"))

    def test_zero_failures_is_a_pass(self):
        def kind(output):
            r = reaction_for({"tool_name": "Bash", "tool_input": {"command": "dotnet test"},
                              "tool_response": {"stdout": output}}, False)
            return r and r["kind"]
        self.assertEqual(kind("Failed: 0, Passed: 12"), "passed")
        self.assertEqual(kind("Tests run: 9, Failures: 0, Errors: 0"), "passed")
        self.assertIsNone(kind("Failed: 2, Passed: 10"))


class Files(unittest.TestCase):
    def test_a_write_waits_out_a_reader(self):
        box = Sandbox()
        self.addCleanup(box.close)
        path = box.state / "a.json"
        _write_json(path, {"n": 1})
        reader = open(path, "rb")                      # (on Windows, replacing an open file is refused)
        threading.Timer(0.08, reader.close).start()
        _write_json(path, {"n": 2})
        self.assertEqual(_load(path), {"n": 2})
        self.assertEqual(list(box.state.glob("*.tmp")), [])

    def test_utf8_settings_with_a_byte_order_mark(self):
        box = Sandbox()
        self.addCleanup(box.close)
        (box.state / "c.json").write_bytes(json.dumps({"weather": "Niš"}, ensure_ascii=False).encode("utf-8-sig"))
        self.assertEqual(_load(box.state / "c.json"), {"weather": "Niš"})

    def test_limits_survive_a_session_that_has_none_yet(self):
        before = {"rate_limits": {"five_hour": {"used_percentage": 40}, "seven_day": {"used_percentage": 9}}}
        new = json.loads(keep_limits(b'{"model": {}}', before))
        self.assertEqual(new["rate_limits"], before["rate_limits"])
        data = b'{"rate_limits": {"five_hour": {"used_percentage": 1}, "seven_day": {"used_percentage": 9}}}'
        self.assertIs(keep_limits(data, before), data)
        self.assertEqual(keep_limits(b"not json", before), b"not json")


class Hooks(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.box.env.pop("PYTHONIOENCODING")           # as Claude Code runs it: the console's own code page

    def rec(self):
        return _load(self.box.state / "sessions" / "test.json")

    def event(self, **ev):
        data = json.dumps({"session_id": "test", "cwd": "/w/Čačak", **ev}, ensure_ascii=False).encode("utf-8")
        self.box.run("hook", stdin=data)

    def test_serbian_and_cyrillic_arrive_intact(self):
        self.event(hook_event_name="PreToolUse", tool_name="Read", tool_input={"file_path": "/w/Čačak/Ноћ.txt"})
        self.assertEqual((self.rec()["headline"], self.rec()["project"]), ("Reading Ноћ.txt", "Čačak"))

    def test_needs_you_ends_when_answered(self):
        self.event(hook_event_name="PreToolUse", tool_name="AskUserQuestion", tool_input={"questions": [{"question": "?"}]})
        self.assertEqual(self.rec()["state"], "needs_you")
        self.event(hook_event_name="PostToolUse", tool_name="AskUserQuestion")
        self.assertEqual(self.rec()["state"], "thinking")

    def test_approval_ends_when_that_tool_has_run(self):
        self.event(hook_event_name="PreToolUse", tool_name="Edit", tool_input={"file_path": "a"})
        self.event(hook_event_name="Notification", notification_type="permission_prompt", message="Edit a?")
        self.event(hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command": "ls"})   # (another tool)
        self.assertEqual(self.rec()["state"], "needs_you")
        self.event(hook_event_name="PostToolUse", tool_name="Edit")
        self.assertEqual(self.rec()["state"], "thinking")


class Drawing(unittest.TestCase):
    def test_no_sixty_minutes(self):
        self.assertEqual([fmt_left(1000 + m * 60, 1000) for m in (9, 41, 50, 52, 61)], ["9m", "50m", "50m", "1h00", "1h00"])
        for s in range(0, 90 * 60, 30):
            self.assertNotEqual(fmt_left(1000 + s, 1000), "60m")

    def test_titles_are_one_line(self):
        self.assertEqual(clean_track("Group\nof blood", "Ki\r\nno", False), ("Group of blood", "Ki no"))

    def test_every_egg_at_every_limit(self):
        from buddy.eggs import EGGS
        from buddy.render.gif import render_gif
        from test_render import BASE
        for egg in EGGS:
            for limit, days in (("5h", 0), ("7d", 1), ("7d", 3)):
                with self.subTest(egg=egg, limit=limit, days=days):
                    render_gif({**BASE, "state": "limited", "limit": limit, "days_left": days, "egg": egg, "sky": None})


if __name__ == "__main__":
    unittest.main()
