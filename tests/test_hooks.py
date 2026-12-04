"""The hook side and the status line, run through the real entry point in a throwaway state folder."""
import json
import shutil
import unittest

import helpers


class Session(unittest.TestCase):
    def setUp(self):
        self.sb = helpers.Sandbox()
        tr = self.sb.dir / "transcript.jsonl"
        tr.write_text(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "Added the shiba to the beach scene."}]}}) + "\n", encoding="utf-8")
        self.transcript = str(tr)

    def tearDown(self):
        self.sb.close()

    def session(self):
        return json.loads((self.sb.state / "sessions" / "test.json").read_text(encoding="utf-8"))

    def test_a_whole_turn(self):
        sb, tr = self.sb, self.transcript
        for ev in ({"hook_event_name": "UserPromptSubmit", "prompt": "add a dog"},
                   {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"file_path": "/x/app.py"}}):
            self.assertEqual(sb.hook(transcript_path=tr, **ev).returncode, 0)
        s = self.session()
        self.assertEqual(s["state"], "working")
        self.assertIn("app.py", s["headline"])
        for ev in ({"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": "/x/app.py"}},
                   {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "pytest -q"}},
                   {"hook_event_name": "PostToolUseFailure", "tool_name": "Bash",
                    "tool_input": {"command": "pytest -q"}, "error": "1 failed"}):
            sb.hook(transcript_path=tr, **ev)
        self.assertEqual(self.session()["reaction"]["kind"], "bug")
        for ev in ({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "git commit -m x"}},
                   {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "git commit -m x"}}):
            sb.hook(transcript_path=tr, **ev)
        self.assertEqual(self.session()["reaction"]["kind"], "party")
        sb.hook(transcript_path=tr, hook_event_name="Notification", message="Claude needs your permission to use Bash")
        self.assertEqual(self.session()["state"], "needs_you")
        sb.hook(transcript_path=tr, hook_event_name="Stop")
        s = self.session()
        self.assertEqual(s["state"], "done")
        self.assertIn("shiba", s["detail"])
        self.assertEqual(s["trail"], ["Edit", "Bash"])

    def test_hooks_never_fail_loudly(self):
        for stdin in (b"", b"not json", b'{"hook_event_name": "Nonsense"}'):
            with self.subTest(stdin=stdin):
                r = self.sb.run("hook", stdin=stdin)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))

    def test_hooks_stay_silent_even_if_the_package_is_missing(self):
        lone = self.sb.dir / "alone"
        lone.mkdir()
        shutil.copy(helpers.ENTRY, lone / "claude_screen.py")
        r = self.sb.run("hook", stdin=b"{}", entry=lone / "claude_screen.py")
        self.assertEqual((r.returncode, r.stderr), (0, b""))

    def test_status_line_is_saved_and_shown(self):
        status = {"model": {"display_name": "Opus 5.5"}, "workspace": {"current_dir": str(helpers.ROOT)},
                  "rate_limits": {"five_hour": {"used_percentage": 64, "resets_at": 1893456000},
                                  "seven_day": {"used_percentage": 23, "resets_at": 1893800000}},
                  "context_window": {"used_percentage": 41}}
        r = self.sb.run("statusline", stdin=json.dumps(status).encode())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Opus 5.5", r.stdout.decode())
        saved = json.loads((self.sb.state / "status.json").read_text())
        self.assertEqual(saved["rate_limits"]["five_hour"]["used_percentage"], 64)

    def test_the_view_follows(self):
        sb, tr = self.sb, self.transcript
        sb.hook(transcript_path=tr, hook_event_name="UserPromptSubmit", prompt="go")
        sb.hook(transcript_path=tr, hook_event_name="PreToolUse", tool_name="Read", tool_input={"file_path": "/x/a.py"})
        r = sb.python("import json; from buddy.view import build_view; v, _ = build_view(); "
                      "print(json.dumps({k: v[k] for k in ('state', 'headline', 'prop')}))")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        v = json.loads(r.stdout)
        self.assertEqual(v["state"], "working")
        self.assertIn(v["prop"], ("magnifier", "coffee"))        # after 23:00 it's coffee, whatever the tool

    def test_props_follow_the_tool(self):
        from buddy.view import prop_for
        for tool, prop in (("Read", "magnifier"), ("Grep", "magnifier"), ("Edit", "pencil"), ("Write", "pencil"),
                           ("Bash", "terminal")):
            with self.subTest(tool=tool):
                self.assertEqual(prop_for(tool), prop)


class Log(unittest.TestCase):
    def test_log_survives_any_title(self):
        """On Windows the log is a redirected stdout that can't encode Cyrillic or Japanese: a song title once
        made every update fail and froze the screen."""
        sb = helpers.Sandbox()
        try:
            env = {**sb.env, "PYTHONIOENCODING": "cp1252"}
            out = sb.dir / "log.txt"
            import subprocess
            import sys
            with open(out, "wb") as f:
                r = subprocess.run([sys.executable, "-c",
                                    'from buddy.config import log; log("easter egg: kino (playing Кино 龍が如く)")'],
                                   env=env, stdout=f, stderr=subprocess.PIPE, cwd=helpers.ROOT, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))
            self.assertIn("Кино 龍が如く", out.read_text(encoding="utf-8"))
        finally:
            sb.close()


if __name__ == "__main__":
    unittest.main()
