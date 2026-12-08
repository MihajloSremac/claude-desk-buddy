"""Sub-agents (background ones keep their helpers until they finish), pressing Esc, the attention pulse's end, and
each session's own model and context."""
import json
import time
import unittest

import helpers

VIEW = ("import json; from buddy.view import build_view; v, m = build_view(); "
        "print(json.dumps({k: v[k] for k in ('state', 'headline', 'detail', 'agents', 'prop', 'model', 'ctx')}))")


class Agents(unittest.TestCase):
    def setUp(self):
        self.sb = helpers.Sandbox()
        self.addCleanup(self.sb.close)

    def view(self):
        r = self.sb.python(VIEW)
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        return json.loads(r.stdout)

    def test_background_agents_stay_until_they_stop(self):
        sb = self.sb
        sb.hook(hook_event_name="UserPromptSubmit", prompt="look into it")
        for a in ("a1", "a2"):                                   # launched; their tool calls return at once
            sb.hook(hook_event_name="PreToolUse", tool_name="Agent", tool_input={"description": "dig " + a})
            sb.hook(hook_event_name="SubagentStart", agent_id=a, agent_type="Explore")
            sb.hook(hook_event_name="PostToolUse", tool_name="Agent", tool_response={"status": "async_launched"})
        sb.hook(hook_event_name="Stop")                          # Claude's turn ends; the agents carry on
        sb.hook(hook_event_name="PreToolUse", agent_id="a2", tool_name="Grep", tool_input={"pattern": "TODO"})
        v = self.view()
        self.assertEqual((v["state"], v["agents"], v["headline"], v["detail"]), ("working", 2, "Searching code", "TODO"))
        sb.hook(hook_event_name="SubagentStop", agent_id="a1")
        self.assertEqual(self.view()["agents"], 1)
        sb.hook(hook_event_name="SubagentStop", agent_id="a2")
        self.assertEqual(self.view()["state"], "done")

    def test_an_agents_tool_call_leaves_the_session_alone(self):
        sb = self.sb
        sb.hook(hook_event_name="PreToolUse", tool_name="Agent", tool_input={"description": "x"})
        sb.hook(hook_event_name="SubagentStart", agent_id="a1", agent_type="Explore")
        sb.hook(hook_event_name="PreToolUse", agent_id="a1", tool_name="Read", tool_input={"file_path": "/x/a.py"})
        rec = json.loads((sb.state / "sessions" / "test.json").read_text())
        self.assertEqual(rec["headline"], "Delegating to an agent")
        self.assertEqual(self.view()["headline"], "Reading a.py")      # (the screen shows the agent's news)

    def test_an_agents_permission_prompt_ends_when_answered(self):
        sb = self.sb
        sb.hook(hook_event_name="PreToolUse", tool_name="Agent", tool_input={"description": "x"})
        sb.hook(hook_event_name="SubagentStart", agent_id="a1", agent_type="general-purpose")
        time.sleep(0.05)
        sb.hook(hook_event_name="PreToolUse", agent_id="a1", tool_name="Bash", tool_input={"command": "rm x"})
        sb.hook(hook_event_name="Notification", notification_type="permission_prompt", message="Bash?")
        self.assertEqual(self.view()["state"], "needs_you")
        sb.hook(hook_event_name="PostToolUse", agent_id="a1", tool_name="Bash", tool_input={"command": "rm x"})
        rec = json.loads((sb.state / "sessions" / "test.json").read_text())
        self.assertEqual((rec["state"], rec["headline"]), ("working", "Delegating to an agent"))

    def test_without_the_new_hooks_it_works_as_before(self):
        sb = self.sb
        sb.hook(hook_event_name="PreToolUse", tool_name="Agent", tool_input={"description": "x"})
        sb.hook(hook_event_name="PreToolUse", agent_id="a1", tool_name="Read", tool_input={"file_path": "/x/a.py"})
        v = self.view()
        self.assertEqual((v["headline"], v["agents"]), ("Reading a.py", 1))


class Esc(unittest.TestCase):
    def setUp(self):
        self.sb = helpers.Sandbox()
        self.addCleanup(self.sb.close)
        self.tr = self.sb.dir / "t.jsonl"
        self.tr.write_text("")

    def say(self, kind, text, ts):
        line = {"type": kind, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ts)) + f".{int(ts % 1 * 1000):03d}Z",
                "message": {"content": [{"type": "text", "text": text}]}}
        with self.tr.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line) + "\n")

    def state(self):
        return json.loads(self.sb.python(VIEW).stdout)

    def test_esc_ends_the_turn(self):
        sb, tr = self.sb, str(self.tr)
        sb.hook(hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": "sleep 99"}, transcript_path=tr)
        time.sleep(0.3)
        self.say("assistant", "running it", time.time())
        self.assertEqual(self.state()["state"], "working")
        self.say("user", "[Request interrupted by user for tool use]", time.time())
        self.assertEqual((self.state()["state"], self.state()["headline"]), ("done", "Stopped"))
        time.sleep(0.5)
        sb.hook(hook_event_name="UserPromptSubmit", prompt="again", transcript_path=tr)    # (before it's written down)
        self.assertEqual(self.state()["state"], "thinking")


class SessionsOwnStatus(unittest.TestCase):
    def test_model_and_context_of_the_session_on_screen(self):
        sb = helpers.Sandbox()
        self.addCleanup(sb.close)
        for sid, model, ctx in (("busy", "Opus 5.5", 77), ("other", "Haiku 5.5", 12)):
            sb.run("statusline", stdin=json.dumps({"session_id": sid, "model": {"display_name": model},
                                                   "context_window": {"used_percentage": ctx}}).encode())
        sb.run("hook", stdin=json.dumps({"session_id": "busy", "hook_event_name": "PreToolUse", "tool_name": "Read",
                                         "tool_input": {"file_path": "a"}}).encode())
        v = json.loads(sb.python(VIEW).stdout)
        self.assertEqual((v["model"], v["ctx"]), ("Opus 5.5", 77))


class Pulse(unittest.TestCase):
    def test_it_stops_after_half_an_hour(self):
        from buddy.daemon import PULSE_AFTER, PULSE_FOR
        self.assertEqual((PULSE_AFTER, PULSE_FOR), (120, 1800))


if __name__ == "__main__":
    unittest.main()
