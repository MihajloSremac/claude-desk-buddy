"""The pile of papers: work that isn't on the remote yet (unpushed commits, uncommitted changes), in real
throwaway git repositories."""
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy.uncommitted import check, pile_size, pile_text

HOURS_AGO = time.time() - 3 * 3600


def git(d, *args, when=None):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    if when:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"@{int(when)} +0000"
    subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True, env=env)


class Pile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.remote, self.repo = root / "remote.git", root / "repo"
        git(root, "init", "-q", "--bare", str(self.remote))
        git(root, "init", "-q", str(self.repo))
        (self.repo / "a.txt").write_text("one")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "first", when=HOURS_AGO - 3600)

    def tearDown(self):
        self.tmp.cleanup()

    def push(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        git(self.repo, "push", "-q", "origin", "HEAD")

    def test_no_remote_nothing_to_say(self):
        (self.repo / "a.txt").write_text("changed")
        self.assertIsNone(check(str(self.repo)))

    def test_all_pushed(self):
        self.push()
        self.assertIsNone(check(str(self.repo)))

    def test_commits_not_pushed(self):
        self.push()
        (self.repo / "a.txt").write_text("two")
        git(self.repo, "commit", "-qam", "second", when=HOURS_AGO)
        (self.repo / "a.txt").write_text("three")
        git(self.repo, "commit", "-qam", "third", when=time.time())
        u = check(str(self.repo))
        self.assertEqual((u["commits"], u["files"]), (2, 0))
        self.assertAlmostEqual(u["since"], HOURS_AGO, delta=2)               # the oldest unpushed commit
        self.assertEqual(pile_text(u), "2 commits not pushed")

    def test_changes_not_committed(self):
        self.push()
        (self.repo / "a.txt").write_text("edited")
        os.utime(self.repo / "a.txt", (HOURS_AGO, HOURS_AGO))
        (self.repo / "new.txt").write_text("new")                           # new since the last commit: counts
        (self.repo / "old-stray.txt").write_text("x")                       # older than the last commit: doesn't
        os.utime(self.repo / "old-stray.txt", (HOURS_AGO - 7200, HOURS_AGO - 7200))
        u = check(str(self.repo))
        self.assertEqual((u["commits"], u["files"]), (0, 2))
        self.assertAlmostEqual(u["since"], HOURS_AGO, delta=2)
        self.assertEqual(pile_text(u), "2 files not committed")

    def test_sizes(self):
        self.assertEqual([pile_size({"files": f, "commits": c}) for f, c in ((1, 0), (2, 2), (0, 12))], [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
