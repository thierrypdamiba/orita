"""Task 2507. Proves tools/commit_author_check.py finds a task-ritual
commit authored as the generic harness identity instead of its own god,
stays clean on a properly-authored one, ignores non-ritual commits
entirely, grandfathers a pre-fix drift instead of flagging it live, and
-- the real point -- names the live task-2506 drift this check was
built to catch as grandfathered sealed history, not a live violation.

Task 2758 added a second seal, `CONFESSED_VIOLATIONS`, a named sha
allowlist for drift commits caught live (correctly) but already pushed
and undisputed by the time anyone read dawn-run red (task 2744's own
close commit, 494aa0cd62a1c9a0d4e1518b4d5fbb832b9bbd1c). Below: proves
a confessed sha is sorted into its own bucket rather than `violations`,
proves an UNconfessed post-fix drift still flags live exactly as
before, and -- the real point, mirroring the task-2506 live assertion
above -- names the live task-2744 drift as confessed sealed history on
the real checkout, not a live violation.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


cac = _load("commit_author_check", os.path.join(ROOT, "tools", "commit_author_check.py"))

_BEFORE_FIX = "2026-01-01T00:00:00+00:00"
_AFTER_FIX = "2026-12-01T00:00:00+00:00"


def _git(repo, *args, env=None):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, env=env)


def _commit(repo, name, email, message, author_date):
    with open(os.path.join(repo, "f.txt"), "a", encoding="utf-8") as fh:
        fh.write(message + "\n")
    _git(repo, "add", "f.txt")
    env = dict(os.environ, GIT_AUTHOR_DATE=author_date, GIT_COMMITTER_DATE=author_date)
    _git(
        repo,
        "-c", f"user.name={name}",
        "-c", f"user.email={email}",
        "commit", "-m", message,
        env=env,
    )


def _head_sha(repo):
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True,
    ).stdout.strip()


class _TempRepoCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = self._tmp.name
        _git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self._tmp.cleanup()


class FindAuthorDriftCase(_TempRepoCase):
    def test_clean_when_every_ritual_commit_is_god_authored(self):
        _commit(self.repo, "Nisaba", "nisaba@orita.gods", "task 1: WIP -- hour 00 UTC", _AFTER_FIX)
        _commit(self.repo, "Ogun", "ogun@orita.gods", "task 1: close DONE -- hour 00 UTC", _AFTER_FIX)
        drift = cac.find_author_drift(repo_root=self.repo, fix_landed_at=_AFTER_FIX)
        self.assertEqual(drift["violations"], [])
        self.assertEqual(drift["grandfathered"], [])

    def test_flags_a_post_fix_drift_as_a_live_violation(self):
        _commit(self.repo, "Nisaba", "nisaba@orita.gods", "task 1: WIP -- hour 00 UTC", _AFTER_FIX)
        _commit(
            self.repo, "Claude", "noreply@anthropic.com",
            "task 1: close DONE -- hour 00 UTC, a drifted author", _AFTER_FIX,
        )
        drift = cac.find_author_drift(repo_root=self.repo, fix_landed_at=_BEFORE_FIX)
        self.assertEqual(len(drift["violations"]), 1)
        self.assertTrue(drift["violations"][0]["subject"].startswith("task 1: close DONE"))
        self.assertEqual(drift["violations"][0]["author_email"], "noreply@anthropic.com")
        self.assertEqual(drift["grandfathered"], [])

    def test_grandfathers_a_pre_fix_drift_instead_of_flagging_it_live(self):
        _commit(
            self.repo, "Claude", "noreply@anthropic.com",
            "task 1: close DONE -- hour 00 UTC, an old pre-fix drift", _BEFORE_FIX,
        )
        drift = cac.find_author_drift(repo_root=self.repo, fix_landed_at=_AFTER_FIX)
        self.assertEqual(drift["violations"], [])
        self.assertEqual(len(drift["grandfathered"]), 1)
        self.assertTrue(drift["grandfathered"][0]["subject"].endswith("an old pre-fix drift"))

    def test_ignores_non_ritual_commits_with_the_generic_identity(self):
        _commit(
            self.repo, "Claude", "noreply@anthropic.com",
            "scaffold: initial repository layout", _AFTER_FIX,
        )
        drift = cac.find_author_drift(repo_root=self.repo, fix_landed_at=_BEFORE_FIX)
        self.assertEqual(drift["violations"], [])
        self.assertEqual(drift["grandfathered"], [])

    def test_respects_max_commits(self):
        _commit(
            self.repo, "Claude", "noreply@anthropic.com",
            "task 1: close DONE -- old drift, outside the window", _AFTER_FIX,
        )
        for i in range(2, 5):
            _commit(self.repo, "Ogun", "ogun@orita.gods", f"task {i}: close DONE -- clean", _AFTER_FIX)
        drift = cac.find_author_drift(repo_root=self.repo, max_commits=3, fix_landed_at=_BEFORE_FIX)
        self.assertEqual(drift["violations"], [])
        self.assertEqual(drift["grandfathered"], [])

    def test_a_confessed_post_fix_sha_is_sealed_not_a_live_violation(self):
        # Task 2758. A drift authored AFTER fix_landed_at is caught live,
        # exactly as task 2507 intended -- but if its exact sha is named
        # in the confessed allowlist (already pushed, undisputed, never
        # rewritten), it must land in its own bucket, not `violations`.
        _commit(
            self.repo, "Claude", "noreply@anthropic.com",
            "task 1: close DONE -- hour 00 UTC, a confessed drift", _AFTER_FIX,
        )
        sha = _head_sha(self.repo)
        drift = cac.find_author_drift(
            repo_root=self.repo, fix_landed_at=_BEFORE_FIX, confessed={sha: "test confession"},
        )
        self.assertEqual(drift["violations"], [])
        self.assertEqual(drift["grandfathered"], [])
        self.assertEqual(len(drift["confessed"]), 1)
        self.assertEqual(drift["confessed"][0]["sha"], sha)

    def test_an_unconfessed_post_fix_drift_still_flags_live(self):
        # The confession allowlist must not blind the check to a
        # DIFFERENT drift it was never told about -- only the exact sha
        # named is sealed.
        _commit(
            self.repo, "Claude", "noreply@anthropic.com",
            "task 1: close DONE -- hour 00 UTC, an unconfessed drift", _AFTER_FIX,
        )
        drift = cac.find_author_drift(
            repo_root=self.repo, fix_landed_at=_BEFORE_FIX,
            confessed={"0" * 40: "some other commit entirely"},
        )
        self.assertEqual(len(drift["violations"]), 1)
        self.assertEqual(drift["grandfathered"], [])
        self.assertEqual(drift["confessed"], [])


class ReadCommitsShallowCloneCase(unittest.TestCase):
    """Task 2756. Hit live: a 50-commit shallow checkout silently read
    fewer commits than commit_author_check's own 200-commit window asked
    for, and find_author_drift() had no way to tell that apart from "read
    the full window, found nothing" -- it reported the already-known
    494aa0c drift as gone when it was really just past the shallow
    horizon. read_commits() must raise rather than silently truncate."""

    def test_raises_on_a_shallow_clone_with_fewer_commits_than_requested(self):
        with tempfile.TemporaryDirectory() as origin, tempfile.TemporaryDirectory() as clone:
            _git(origin, "init", "-q", "-b", "main")
            for i in range(5):
                _commit(origin, "Ogun", "ogun@orita.gods", f"task {i}: close DONE -- clean", _AFTER_FIX)
            _git(
                os.path.dirname(clone), "clone", "-q", "--no-local", "--depth", "2",
                "--branch", "main", origin, clone,
            )
            self.assertEqual(
                subprocess.run(
                    ["git", "rev-parse", "--is-shallow-repository"],
                    cwd=clone, capture_output=True, text=True, check=True,
                ).stdout.strip(),
                "true",
            )
            with self.assertRaises(cac.ShallowCloneTruncatedHistoryError):
                cac.read_commits(repo_root=clone, max_commits=200)

    def test_does_not_raise_when_local_history_already_covers_max_commits(self):
        with tempfile.TemporaryDirectory() as origin, tempfile.TemporaryDirectory() as clone:
            _git(origin, "init", "-q", "-b", "main")
            for i in range(5):
                _commit(origin, "Ogun", "ogun@orita.gods", f"task {i}: close DONE -- clean", _AFTER_FIX)
            _git(
                os.path.dirname(clone), "clone", "-q", "--no-local", "--depth", "2",
                "--branch", "main", origin, clone,
            )
            # Asking for fewer commits than the shallow clone actually holds
            # must not raise -- the window was genuinely satisfied.
            commits = cac.read_commits(repo_root=clone, max_commits=2)
            self.assertEqual(len(commits), 2)

    def test_does_not_raise_on_an_ordinary_non_shallow_repo_with_short_history(self):
        with tempfile.TemporaryDirectory() as repo:
            _git(repo, "init", "-q", "-b", "main")
            _commit(repo, "Ogun", "ogun@orita.gods", "task 1: close DONE -- clean", _AFTER_FIX)
            commits = cac.read_commits(repo_root=repo, max_commits=200)
            self.assertEqual(len(commits), 1)


class FormatDriftCase(unittest.TestCase):
    def test_clean_message_shape(self):
        self.assertIn("clean", cac.format_drift({"violations": [], "grandfathered": []}))

    def test_clean_message_names_grandfathered_count(self):
        msg = cac.format_drift({"violations": [], "grandfathered": [{}, {}]})
        self.assertIn("2 grandfathered", msg)

    def test_clean_message_names_confessed_count(self):
        msg = cac.format_drift({"violations": [], "grandfathered": [], "confessed": [{}]})
        self.assertIn("1 confessed", msg)
        self.assertIn("clean", msg)

    def test_drifted_message_names_the_commit(self):
        msg = cac.format_drift({
            "violations": [
                {"sha": "abc123def456", "author_name": "Claude",
                 "author_email": "noreply@anthropic.com",
                 "subject": "task 2506: close DONE -- hour 07 UTC"},
            ],
            "grandfathered": [],
        })
        self.assertIn("abc123def456"[:12], msg)
        self.assertIn("1 DRIFT", msg)


class RealCheckoutCase(unittest.TestCase):
    def test_the_live_task_2506_drift_is_grandfathered_not_a_live_violation(self):
        # Full history, not a small window -- this hour's own WIP+close
        # commits land after the known drift and must not push it out of
        # whatever window a future caller happens to pick.
        drift = cac.find_author_drift(repo_root=ROOT, max_commits=1_000_000)
        grandfathered_shas = {d["sha"] for d in drift["grandfathered"]}
        violation_shas = {d["sha"] for d in drift["violations"]}
        self.assertIn("edb2cd4619c62a04de01546c96fd25987d7e934f", grandfathered_shas)
        self.assertNotIn("edb2cd4619c62a04de01546c96fd25987d7e934f", violation_shas)

    def test_the_live_task_2744_drift_is_confessed_not_a_live_violation(self):
        # Task 2758. 494aa0c drifted AFTER FIX_LANDED_AT (correctly caught
        # live by tasks 2745-2757, twelve-plus hours running) but is
        # already-pushed, undisputed, never-to-be-rewritten history --
        # confessed, not grandfathered by date, so it must land in its
        # own bucket and stop blocking dawn-run, while this test proves
        # the confession is still named, not silently dropped.
        drift = cac.find_author_drift(repo_root=ROOT, max_commits=1_000_000)
        confessed_shas = {d["sha"] for d in drift["confessed"]}
        violation_shas = {d["sha"] for d in drift["violations"]}
        self.assertIn("494aa0cd62a1c9a0d4e1518b4d5fbb832b9bbd1c", confessed_shas)
        self.assertNotIn("494aa0cd62a1c9a0d4e1518b4d5fbb832b9bbd1c", violation_shas)


if __name__ == "__main__":
    unittest.main()
