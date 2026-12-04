"""Shared bits for the tests: run the real entry point in a throwaway state folder."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = ROOT / "claude_screen.py"
sys.path.insert(0, str(ROOT))


class Sandbox:
    """A temporary state folder and settings file. The updater is switched off in it ("disabled"), so a hook
    that would start one doesn't, and nothing here can reach a real screen."""

    def __init__(self, settings=None):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.state = self.dir / "state"
        self.config = self.dir / "config"
        self.state.mkdir()
        self.config.mkdir()
        (self.state / "disabled").write_text("off")
        (self.config / "claude-screen.json").write_text(json.dumps(settings or {"music": False, "games": False}))
        self.env = {**os.environ, "CLAUDE_SCREEN_DIR": str(self.state), "CLAUDE_CONFIG_DIR": str(self.config),
                    "CLAUDE_SCREEN_PORT": "47898", "PYTHONIOENCODING": "utf-8"}

    def run(self, *args, stdin=b"", entry=ENTRY):
        return subprocess.run([sys.executable, str(entry), *args], input=stdin, env=self.env, capture_output=True,
                              timeout=60)

    def hook(self, **event):
        return self.run("hook", stdin=json.dumps({"session_id": "test", "cwd": str(ROOT), **event}).encode())

    def python(self, code):
        """Run code with this sandbox's state folder (paths are read when buddy is imported)."""
        return subprocess.run([sys.executable, "-c", code], env=self.env, capture_output=True, timeout=120, cwd=ROOT)

    def close(self):
        self._tmp.cleanup()
