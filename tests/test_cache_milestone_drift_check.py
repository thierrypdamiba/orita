"""Task 2763. Proves tools/cache_milestone_drift_check.py catches the exact
shape task 2763 found live: a milestone-matching commit the cache either
never ingested, or ingested with a title truncated short of the keyword
that would have made it match -- and stays clean against this checkout's
own real, already-corrected cache.
"""
import importlib.util
import json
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


cmdc = _load("cache_milestone_drift_check", os.path.join(ROOT, "tools", "cache_milestone_drift_check.py"))


def _init_repo(tmp, commits):
    """commits: list of (author_name, author_date_iso, subject) or
    (author_name, author_date_iso, subject, committer_date_iso). Returns
    the repo dir. Each commit touches a uniquely-named file so there is
    always something real to commit."""
    repo = os.path.join(tmp, "repo")
    os.makedirs(repo)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    for i, commit in enumerate(commits):
        if len(commit) == 4:
            author, date, subject, committer_date = commit
        else:
            author, date, subject = commit
            committer_date = date
        fname = os.path.join(repo, f"f{i}.txt")
        with open(fname, "w", encoding="utf-8") as f:
            f.write(str(i))
        subprocess.run(["git", "add", f"f{i}.txt"], cwd=repo, check=True)
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": author,
            "GIT_AUTHOR_EMAIL": f"{author.lower()}@orita.gods",
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_NAME": author,
            "GIT_COMMITTER_EMAIL": f"{author.lower()}@orita.gods",
            "GIT_COMMITTER_DATE": committer_date,
        }
        subprocess.run(["git", "commit", "-q", "-m", subject], cwd=repo, check=True, env=env)
    return repo


def _sha(repo, index_from_end=0):
    out = subprocess.run(
        ["git", "log", "--pretty=format:%H"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    return out[index_from_end]


def _write_cache(tmp, entries):
    path = os.path.join(tmp, "cache.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f)
    return path


class CacheMilestoneIdsCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.tmp]))

    def test_matches_a_keyword_title_commit(self):
        path = _write_cache(self.tmp, [
            {"kind": "commit", "id": "abc1234", "title": "ship the fencepost report", "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
        ])
        self.assertEqual(cmdc.cache_milestone_ids(path), {"abc1234"})

    def test_excludes_quiet_voice_authors_even_on_keyword_match(self):
        path = _write_cache(self.tmp, [
            {"kind": "commit", "id": "abc1234", "title": "fencepost dogfood ritual", "ts": "2026-07-13T00:00:00Z", "author": "Nyx"},
        ])
        self.assertEqual(cmdc.cache_milestone_ids(path), set())

    def test_excludes_commits_before_account_live_since(self):
        path = _write_cache(self.tmp, [
            {"kind": "commit", "id": "abc1234", "title": "fencepost scaffold", "ts": "2026-07-01T00:00:00Z", "author": "Nisaba"},
        ])
        self.assertEqual(cmdc.cache_milestone_ids(path), set())

    def test_excludes_non_commit_events_and_non_matching_titles(self):
        path = _write_cache(self.tmp, [
            {"kind": "release", "id": "v1.0", "title": "fencepost v1.0", "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
            {"kind": "commit", "id": "def5678", "title": "fix a typo", "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
        ])
        self.assertEqual(cmdc.cache_milestone_ids(path), set())


class GroundTruthMilestoneIdsCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.tmp]))

    def test_reads_the_full_untruncated_subject_line(self):
        long_subject = (
            "task 9: re-render the drafts -- a second fencepost ledger seal "
            "landed after the drafts were first rendered"
        )
        repo = _init_repo(self.tmp, [("Nisaba", "2026-07-13T00:00:00+00:00", long_subject)])
        truth = cmdc.ground_truth_milestone_ids(repo)
        self.assertEqual(truth, {_sha(repo)[:7]})

    def test_until_excludes_a_commit_after_the_bound(self):
        # The exact shape task 2763's own next hour found live: a commit
        # newer than the cache's own cache_max_ts can never have been
        # ingested yet -- it isn't drift, it's the hour still in flight.
        repo = _init_repo(self.tmp, [
            ("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report"),
            ("Nisaba", "2026-07-14T00:00:00+00:00", "fencepost dogfood, hour 2"),
        ])
        truth_bounded = cmdc.ground_truth_milestone_ids(repo, until="2026-07-13T12:00:00+00:00")
        self.assertEqual(truth_bounded, {_sha(repo, 1)[:7]})

    def test_until_none_includes_every_commit(self):
        repo = _init_repo(self.tmp, [
            ("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report"),
            ("Nisaba", "2026-07-14T00:00:00+00:00", "fencepost dogfood, hour 2"),
        ])
        truth = cmdc.ground_truth_milestone_ids(repo)
        self.assertEqual(truth, {_sha(repo)[:7], _sha(repo, 1)[:7]})

    def test_excludes_quiet_voice_authors(self):
        repo = _init_repo(self.tmp, [("Zashiki-Warashi", "2026-07-13T00:00:00+00:00", "fencepost dogfood note")])
        self.assertEqual(cmdc.ground_truth_milestone_ids(repo), set())

    def test_excludes_commits_with_no_keyword(self):
        repo = _init_repo(self.tmp, [("Nisaba", "2026-07-13T00:00:00+00:00", "fix a typo in the readme")])
        self.assertEqual(cmdc.ground_truth_milestone_ids(repo), set())

    def test_until_bound_is_checked_against_author_date_not_committer_date(self):
        # Task 3126's own live shape: a commit whose committer date lands
        # after `until` (a hook delayed the real `git commit` by 45s) but
        # whose author date -- what the cache's own `ts` is keyed by --
        # lands at or before it. The cache correctly holds this commit;
        # the bound must not exclude it on a date field the cache never
        # used in the first place.
        repo = _init_repo(self.tmp, [
            ("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report", "2026-07-13T00:00:45+00:00"),
        ])
        truth = cmdc.ground_truth_milestone_ids(repo, until="2026-07-13T00:00:00+00:00")
        self.assertEqual(truth, {_sha(repo)[:7]})


class CacheMaxTsCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.tmp]))

    def test_returns_the_newest_ts(self):
        path = _write_cache(self.tmp, [
            {"kind": "commit", "id": "a", "title": "x", "ts": "2026-07-13T00:00:00Z", "author": "N"},
            {"kind": "commit", "id": "b", "title": "y", "ts": "2026-07-15T00:00:00Z", "author": "N"},
        ])
        self.assertEqual(cmdc.cache_max_ts(path), "2026-07-15T00:00:00Z")

    def test_empty_cache_returns_none(self):
        path = _write_cache(self.tmp, [])
        self.assertIsNone(cmdc.cache_max_ts(path))


class CheckDriftCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.tmp]))

    def test_clean_when_a_newer_milestone_commit_exists_past_the_caches_own_max_ts(self):
        # The exact live bug this hour's own fix closed: the tip commit
        # that is in the middle of updating the cache can never be
        # ingested into the very file it is writing -- comparing against
        # cache_max_ts rather than "now" means that is not drift.
        repo = _init_repo(self.tmp, [
            ("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report"),
            ("Nisaba", "2026-07-14T00:00:00+00:00", "fencepost dogfood, hour 2 (not yet ingested)"),
        ])
        older_sha7 = _sha(repo, 1)[:7]
        cache_path = _write_cache(self.tmp, [
            {"kind": "commit", "id": older_sha7, "title": "ship the fencepost report", "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
        ])
        result = cmdc.check_drift(cache_path=cache_path, repo_root=repo)
        self.assertTrue(result["clean"], result)

    def test_clean_when_cache_matches_git_log_exactly(self):
        repo = _init_repo(self.tmp, [("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report")])
        sha7 = _sha(repo)[:7]
        cache_path = _write_cache(self.tmp, [
            {"kind": "commit", "id": sha7, "title": "ship the fencepost report", "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
        ])
        result = cmdc.check_drift(cache_path=cache_path, repo_root=repo)
        self.assertTrue(result["clean"])
        self.assertEqual(result["missing_from_cache"], [])
        self.assertEqual(result["extra_in_cache"], [])

    def test_flags_a_commit_missing_from_the_cache_outright(self):
        # The exact shape of task 2763's own 8998eac: a real milestone
        # commit in git history that no hour's delta ingest ever captured.
        repo = _init_repo(self.tmp, [("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report")])
        cache_path = _write_cache(self.tmp, [])
        result = cmdc.check_drift(cache_path=cache_path, repo_root=repo)
        self.assertFalse(result["clean"])
        self.assertEqual(result["missing_from_cache"], [_sha(repo)[:7]])
        self.assertEqual(result["extra_in_cache"], [])

    def test_flags_a_commit_cached_with_a_title_truncated_short_of_the_keyword(self):
        # The exact shape of task 2763's own 716b67c: present in the
        # cache, but its stored title was hand-truncated before the
        # clause that actually carries the milestone keyword.
        full_subject = "re-render the drafts -- a second fencepost ledger seal landed"
        repo = _init_repo(self.tmp, [("Nisaba", "2026-07-13T00:00:00+00:00", full_subject)])
        sha7 = _sha(repo)[:7]
        truncated_title = "re-render the drafts"
        cache_path = _write_cache(self.tmp, [
            {"kind": "commit", "id": sha7, "title": truncated_title, "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
        ])
        result = cmdc.check_drift(cache_path=cache_path, repo_root=repo)
        self.assertFalse(result["clean"])
        self.assertEqual(result["missing_from_cache"], [sha7])

    def test_clean_when_the_caches_own_closing_commit_has_a_later_committer_date(self):
        # Task 3126's own live shape, one layer up: check_drift must not
        # flag the cache's own just-ingested closing commit as "extra"
        # merely because a hook pushed its committer date a few seconds
        # past its own author date (the field cache_max_ts/ts actually use).
        repo = _init_repo(self.tmp, [
            ("Nisaba", "2026-07-13T00:00:00+00:00", "ship the fencepost report", "2026-07-13T00:00:45+00:00"),
        ])
        sha7 = _sha(repo)[:7]
        cache_path = _write_cache(self.tmp, [
            {"kind": "commit", "id": sha7, "title": "ship the fencepost report", "ts": "2026-07-13T00:00:00Z", "author": "Nisaba"},
        ])
        result = cmdc.check_drift(cache_path=cache_path, repo_root=repo)
        self.assertTrue(result["clean"], result)

    def test_format_result_names_clean(self):
        result = {"clean": True, "cache_count": 5, "ground_truth_count": 5, "missing_from_cache": [], "extra_in_cache": []}
        self.assertIn("clean", cmdc.format_result(result))

    def test_format_result_names_each_missing_id(self):
        result = {
            "clean": False, "cache_count": 4, "ground_truth_count": 5,
            "missing_from_cache": ["abc1234"], "extra_in_cache": [],
        }
        rendered = cmdc.format_result(result)
        self.assertIn("DRIFT", rendered)
        self.assertIn("abc1234", rendered)


class RealLiveStateCase(unittest.TestCase):
    """Task 2763's own live fix, verified against the real checkout and
    the real, already-corrected cache rather than assumed from the hour's
    own narrative alone."""

    def test_real_live_cache_has_no_drift_against_this_checkouts_own_git_log(self):
        result = cmdc.check_drift()
        self.assertTrue(
            result["clean"],
            f"expected no drift after task 2763's fix, got {result!r}",
        )


if __name__ == "__main__":
    unittest.main()
