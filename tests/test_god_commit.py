"""Task 2745. Esu-Elegba's own fix for the exact slip
commit_author_check.py (task 2507) was built to catch after the fact --
task 2744's own close commit landed authored as the generic harness
identity instead of its owner god. Proves tools/god_commit.sh cannot
land a commit without a known god slug, never falls back to a default
identity, and produces exactly the author pair commit_author_check.py
requires.
"""
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "tools", "god_commit.sh")
GENERIC_AUTHOR_EMAIL = "noreply@anthropic.com"


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def _git_quiet(repo, *args):
    subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True, text=True, check=True,
    )


class GodCommitCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "repo")
        _git_quiet(self.tmp.name, "init", "--initial-branch=main", self.repo)
        # No user.name/user.email configured at all -- a bare commit here
        # would fail outright, which is the point: god_commit.sh must
        # supply a full identity itself, every time, never partially.
        with open(os.path.join(self.repo, "f.txt"), "w") as f:
            f.write("one\n")
        _git_quiet(self.repo, "add", "f.txt")

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, *args):
        return subprocess.run(
            ["bash", SCRIPT, *args], cwd=self.repo, capture_output=True, text=True
        )

    def _last_author(self):
        name = _git(self.repo, "log", "-1", "--format=%an")
        email = _git(self.repo, "log", "-1", "--format=%ae")
        return name, email

    def test_known_slug_commits_as_that_god(self):
        result = self._run("kwaku-ananse", "-m", "task 1: real work")
        self.assertEqual(result.returncode, 0, result.stderr)
        name, email = self._last_author()
        self.assertEqual(name, "Kwaku Ananse")
        self.assertEqual(email, "kwaku-ananse@orita.gods")

    def test_every_listed_slug_round_trips_to_its_own_email(self):
        listing = subprocess.run(
            ["bash", SCRIPT, "--list"], capture_output=True, text=True, check=True
        ).stdout
        slugs = [line.split(" -> ", 1)[0] for line in listing.splitlines() if line.strip()]
        self.assertGreaterEqual(len(slugs), 9)
        for slug in slugs:
            with open(os.path.join(self.repo, "f.txt"), "a") as f:
                f.write(f"{slug}\n")
            _git_quiet(self.repo, "add", "f.txt")
            result = self._run(slug, "-m", f"task 1: {slug} commits")
            self.assertEqual(result.returncode, 0, result.stderr)
            _, email = self._last_author()
            self.assertEqual(email, f"{slug}@orita.gods")

    def test_unknown_slug_refuses_rather_than_falls_back(self):
        result = self._run("not-a-real-god", "-m", "task 1: should never land")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a known god slug", result.stderr)
        # Nothing committed -- still just the initial, un-committed add.
        log = subprocess.run(
            ["git", "-C", self.repo, "log"], capture_output=True, text=True
        )
        self.assertNotEqual(log.returncode, 0)  # no commits exist yet

    def test_never_falls_back_to_the_generic_harness_identity(self):
        result = self._run("not-a-real-god", "-m", "task 1: should never land")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(GENERIC_AUTHOR_EMAIL, result.stdout + result.stderr)

    def test_missing_slug_is_a_usage_error_not_a_default_commit(self):
        result = self._run()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage:", result.stderr)

    def test_missing_commit_args_refuses_rather_than_commits_empty_message(self):
        result = self._run("ogun")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no git-commit arguments", result.stderr)

    def test_list_covers_exactly_the_houses_directory(self):
        houses = sorted(
            name for name in os.listdir(os.path.join(ROOT, "houses"))
            if os.path.isdir(os.path.join(ROOT, "houses", name))
        )
        listing = subprocess.run(
            ["bash", SCRIPT, "--list"], capture_output=True, text=True, check=True
        ).stdout
        slugs = sorted(line.split(" -> ", 1)[0] for line in listing.splitlines() if line.strip())
        self.assertEqual(slugs, houses)

    def test_extra_commit_flags_pass_through_untouched(self):
        result = self._run("nisaba", "--allow-empty", "-m", "task 1: empty but real")
        self.assertEqual(result.returncode, 0, result.stderr)
        subject = _git(self.repo, "log", "-1", "--format=%s")
        self.assertEqual(subject, "task 1: empty but real")


if __name__ == "__main__":
    unittest.main()
