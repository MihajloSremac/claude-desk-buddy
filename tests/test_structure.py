"""The package holds together: every module imports, and every easter egg is complete."""
import importlib
import pkgutil
import unittest

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)


class Imports(unittest.TestCase):
    def test_every_module_imports(self):
        """A stale `from x import y` only fails when the module is imported: import them all."""
        import buddy
        names = [m.name for m in pkgutil.walk_packages(buddy.__path__, "buddy.")]
        self.assertGreater(len(names), 20)
        for name in names:
            with self.subTest(module=name):
                importlib.import_module(name)

    def test_hooks_do_not_load_pillow(self):
        """Hooks run on every tool call: they must stay light."""
        sb = helpers.Sandbox()
        try:
            r = sb.python("import sys, buddy.hooks; print('PIL' in sys.modules)")
            self.assertEqual(r.stdout.decode().strip(), "False", r.stderr.decode())
        finally:
            sb.close()


class Eggs(unittest.TestCase):
    def test_every_egg_is_complete(self):
        from buddy.eggs import ALL, EGGS
        from buddy.eggs.base import Egg
        from buddy.render.mascot import HATS, OUTFITS
        self.assertEqual(len(EGGS), len(ALL), "two eggs share a key")
        for egg in ALL:
            with self.subTest(egg=egg.key):
                self.assertTrue(egg.key and egg.name)
                self.assertIn(egg.key, OUTFITS, "no outfit registered under the egg's key")
                self.assertIsNot(type(egg).idle, Egg.idle, "every egg needs an idle scene")
                self.assertTrue(egg.music or egg.programs, "nothing would ever turn it on")
                if egg.programs:
                    self.assertTrue(egg.line, "a game needs a subtitle")
                hats = {}
                egg.dress(hats, {"eggscene": None, "state": "idle"})
                if hats.get("hat"):
                    self.assertIn(hats["hat"], HATS)

    def test_nothing_outside_the_eggs_names_a_game(self):
        """Adding a game should only ever mean adding a file to buddy/eggs/."""
        from pathlib import Path
        from buddy.eggs import ALL
        root = Path(helpers.ROOT) / "buddy"
        words = [e.key for e in ALL] + ["kiryu", "okinawa", "capirote"]
        for p in root.rglob("*.py"):
            if "eggs" in p.parts:
                continue
            code = "\n".join(line.split("#")[0] for line in p.read_text(encoding="utf-8").splitlines())
            for w in words:
                with self.subTest(file=p.name, word=w):
                    self.assertNotIn(f'"{w}"', code.lower())


if __name__ == "__main__":
    unittest.main()
