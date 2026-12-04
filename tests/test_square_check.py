"""Task 70. The square's own read, made testable: proves the "has anything
in the open issues/PRs changed since last hour" call -- made by hand in
every BUILDLOG ritual line since `ritual_check.py` explicitly scoped the
square out -- resolves the same way every time, instead of by recall.
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load():
    spec = importlib.util.spec_from_file_location(
        "square_check", os.path.join(ROOT, "tools", "square_check.py")
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


sc = _load()
LOG_DEFAULT = sc.LOG

ISSUES_BASE = [
    {"number": 1, "updated_at": "2026-07-11T10:58:21Z"},
    {"number": 2, "updated_at": "2026-07-11T10:58:22Z"},
    {"number": 3, "updated_at": "2026-07-11T10:58:24Z"},
    {"number": 5, "updated_at": "2026-07-12T06:43:35Z"},
]
PRS_NONE = []


class _TempLogCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".jsonl")
        os.close(fd)
        os.remove(self.path)  # record_square_check/_append must create it fresh

    def tearDown(self):
        if os.path.exists(self.path):
            os.remove(self.path)


class TestComputeSquareState(unittest.TestCase):
    def test_folds_issue_and_pr_numbers(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        self.assertEqual(state["issue_numbers"], [1, 2, 3, 5])
        self.assertEqual(state["pr_numbers"], [])

    def test_max_updated_at_is_the_latest_across_issues_and_prs(self):
        state = sc.compute_square_state(
            ISSUES_BASE, [{"number": 7, "updated_at": "2026-07-14T20:00:00Z"}]
        )
        self.assertEqual(state["max_updated_at"], "2026-07-14T20:00:00Z")

    def test_max_updated_at_is_none_when_the_square_is_empty(self):
        state = sc.compute_square_state([], [])
        self.assertIsNone(state["max_updated_at"])

    def test_sorts_issue_numbers_regardless_of_input_order(self):
        shuffled = [ISSUES_BASE[2], ISSUES_BASE[0], ISSUES_BASE[3], ISSUES_BASE[1]]
        state = sc.compute_square_state(shuffled, PRS_NONE)
        self.assertEqual(state["issue_numbers"], [1, 2, 3, 5])

    def test_rejects_a_closed_issue_slipped_in_from_an_unfiltered_api_dump(self):
        # Task 2890: a raw `gh api .../issues?state=all` response handed
        # straight through, instead of pre-filtered to open-only, must fail
        # loudly here rather than silently count a closed issue as open.
        tainted = ISSUES_BASE + [
            {"number": 4, "updated_at": "2026-07-12T05:58:03Z", "state": "closed"}
        ]
        with self.assertRaises(ValueError):
            sc.compute_square_state(tainted, PRS_NONE)

    def test_rejects_a_closed_pr_slipped_in_from_an_unfiltered_api_dump(self):
        tainted = [{"number": 9, "updated_at": "2026-07-12T05:58:03Z", "state": "closed"}]
        with self.assertRaises(ValueError):
            sc.compute_square_state(ISSUES_BASE, tainted)

    def test_an_explicit_open_state_on_the_input_is_still_accepted(self):
        # Callers are not required to strip `state` first -- only a non-open
        # value is a problem.
        openish = [dict(ISSUES_BASE[0], state="open")]
        state = sc.compute_square_state(openish, PRS_NONE)
        self.assertEqual(state["issue_numbers"], [1])


class TestRecordSquareCheck(_TempLogCase):
    def test_records_a_line(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T21:00:00Z", path=self.path)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 1)

    def test_never_edits_a_prior_line(self):
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path) as f:
            before = f.readlines()
        state2 = sc.compute_square_state(
            ISSUES_BASE + [{"number": 6, "updated_at": "2026-07-14T21:00:00Z"}],
            PRS_NONE,
        )
        sc.record_square_check(state2, "2026-07-14T21:00:00Z", path=self.path)
        with open(self.path) as f:
            after = f.readlines()
        self.assertEqual(after[0], before[0])
        self.assertEqual(len(after), len(before) + 1)

    def test_returns_true_when_a_line_is_written(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        wrote = sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        self.assertTrue(wrote)


class TestRecordSquareCheckDedup(_TempLogCase):
    """Task 497: `record_square_check` used to write unconditionally on every
    call, the exact self-inflicted-duplicate-line class task 487 already
    closed in this file's siblings (`scribe_growth_check`/`word_watch`) --
    the real `HAND/square-check-log.jsonl` already carries byte-identical
    consecutive lines from repeat same-hour `ritual_check.py` runs. A repeat
    observation of the same unchanged square carries no new information and
    must not cost a line."""

    def test_identical_state_is_not_recorded_twice(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-16T18:03:00Z", path=self.path)
        wrote = sc.record_square_check(state, "2026-07-16T18:03:00Z", path=self.path)
        self.assertFalse(wrote)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 1)

    def test_identical_state_skipped_even_with_a_different_checked_at(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-16T18:03:00Z", path=self.path)
        wrote = sc.record_square_check(state, "2026-07-16T20:04:07Z", path=self.path)
        self.assertFalse(wrote)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 1)

    def test_a_real_change_after_a_duplicate_still_writes(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-16T18:03:00Z", path=self.path)
        sc.record_square_check(state, "2026-07-16T18:03:00Z", path=self.path)  # skipped
        changed = sc.compute_square_state(
            ISSUES_BASE + [{"number": 6, "updated_at": "2026-07-16T20:00:00Z"}],
            PRS_NONE,
        )
        wrote = sc.record_square_check(changed, "2026-07-16T20:04:07Z", path=self.path)
        self.assertTrue(wrote)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 2)

    def test_max_updated_at_moving_counts_as_a_real_change(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-16T18:03:00Z", path=self.path)
        commented = [dict(i) for i in ISSUES_BASE]
        commented[0]["updated_at"] = "2026-07-16T19:00:00Z"
        moved = sc.compute_square_state(commented, PRS_NONE)
        wrote = sc.record_square_check(moved, "2026-07-16T20:04:07Z", path=self.path)
        self.assertTrue(wrote)

    def test_no_prior_check_always_writes(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        wrote = sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        self.assertTrue(wrote)

    def test_malformed_tip_does_not_block_a_non_empty_write(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path, "a") as f:
            f.write("not valid json garbage\n")
        wrote = sc.record_square_check(state, "2026-07-14T21:00:00Z", path=self.path)
        self.assertTrue(wrote)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 3)


class TestRecordSquareCheckDegenerateGuard(_TempLogCase):
    """Task 124: an all-empty state must never silently overwrite a real,
    non-empty prior baseline -- the exact way four bogus lines landed in the
    real HAND/square-check-log.jsonl on 2026-07-18."""

    def test_refuses_empty_over_non_empty_baseline(self):
        real = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(real, "2026-07-18T02:11:15Z", path=self.path)
        empty = sc.compute_square_state([], [])
        with self.assertRaises(sc.DegenerateSquareStateError):
            sc.record_square_check(empty, "2026-07-18T04:02:23Z", path=self.path)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 1)  # nothing new was written

    def test_force_true_still_allows_it(self):
        real = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(real, "2026-07-18T02:11:15Z", path=self.path)
        empty = sc.compute_square_state([], [])
        sc.record_square_check(empty, "2026-07-18T04:02:23Z", path=self.path, force=True)
        last = sc.last_square_state(path=self.path)
        self.assertEqual(last["issue_numbers"], [])

    def test_empty_over_no_prior_check_is_allowed(self):
        empty = sc.compute_square_state([], [])
        sc.record_square_check(empty, "2026-07-18T04:02:23Z", path=self.path)
        last = sc.last_square_state(path=self.path)
        self.assertEqual(last["issue_numbers"], [])

    def test_empty_over_empty_prior_baseline_is_allowed(self):
        # Task 497: two identical empty observations now dedup to one line
        # (no DegenerateSquareStateError either way) -- "allowed" no longer
        # means "always writes a new line", the same semantic shift task 487
        # already made for this file's siblings.
        empty = sc.compute_square_state([], [])
        sc.record_square_check(empty, "2026-07-18T02:00:00Z", path=self.path)
        wrote = sc.record_square_check(empty, "2026-07-18T03:00:00Z", path=self.path)
        self.assertFalse(wrote)
        with open(self.path) as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 1)

    def test_ordinary_non_empty_record_is_unaffected(self):
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-18T02:11:15Z", path=self.path)
        state2 = sc.compute_square_state(
            ISSUES_BASE + [{"number": 6, "updated_at": "2026-07-18T05:00:00Z"}],
            PRS_NONE,
        )
        sc.record_square_check(state2, "2026-07-18T05:00:00Z", path=self.path)
        last = sc.last_square_state(path=self.path)
        self.assertEqual(last["issue_numbers"], [1, 2, 3, 5, 6])


class TestCliRecordRefusal(_TempLogCase):
    def _write_state(self, path, payload):
        with open(path, "w") as f:
            json.dump(payload, f)

    def test_cli_record_refuses_malformed_state_json(self):
        real = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(real, "2026-07-18T02:11:15Z", path=self.path)
        sc.LOG = self.path
        try:
            fd, state_path = tempfile.mkstemp(suffix=".json")
            os.close(fd)
            self._write_state(state_path, {})  # missing issues/prs entirely
            rc = sc.main(["square_check.py", "record", state_path, "2026-07-18T04:02:23Z"])
            self.assertEqual(rc, 1)
            with open(self.path) as f:
                lines = [ln for ln in f if ln.strip()]
            self.assertEqual(len(lines), 1)  # still just the real entry
        finally:
            sc.LOG = LOG_DEFAULT
            os.remove(state_path)

    def test_cli_record_force_flag_allows_malformed_state_json(self):
        real = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(real, "2026-07-18T02:11:15Z", path=self.path)
        sc.LOG = self.path
        try:
            fd, state_path = tempfile.mkstemp(suffix=".json")
            os.close(fd)
            self._write_state(state_path, {})
            rc = sc.main(
                ["square_check.py", "record", state_path, "2026-07-18T04:02:23Z", "--force"]
            )
            self.assertEqual(rc, 0)
            with open(self.path) as f:
                lines = [ln for ln in f if ln.strip()]
            self.assertEqual(len(lines), 2)
        finally:
            sc.LOG = LOG_DEFAULT
            os.remove(state_path)

    def test_cli_check_raises_named_error_on_non_dict_state_json(self):
        # <state.json> used to hand a bare `json.load(f)` result straight
        # to `raw.get("issues", [])`, crashing with a bare AttributeError
        # on anything but a real dict -- the same valid-JSON-wrong-shape
        # crash class task 364 fixed for ritual_check.py's own CLI. Must
        # now raise the named SquareCheckArgError instead.
        fd, state_path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            self._write_state(state_path, [1, 2, 3])
            with self.assertRaises(sc.SquareCheckArgError):
                sc.main(["square_check.py", "check", state_path])
        finally:
            os.remove(state_path)

    def test_cli_check_well_formed_state_json_still_works(self):
        fd, state_path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            self._write_state(state_path, {"issues": [], "prs": []})
            rc = sc.main(["square_check.py", "check", state_path])
            self.assertEqual(rc, 0)
        finally:
            os.remove(state_path)


class TestLastSquareState(_TempLogCase):
    def test_none_when_never_checked(self):
        self.assertIsNone(sc.last_square_state(path=self.path))

    def test_returns_the_most_recent_not_the_first(self):
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-14T20:00:00Z", path=self.path)
        state2 = sc.compute_square_state(
            ISSUES_BASE + [{"number": 6, "updated_at": "2026-07-14T21:00:00Z"}],
            PRS_NONE,
        )
        sc.record_square_check(state2, "2026-07-14T21:00:00Z", path=self.path)
        last = sc.last_square_state(path=self.path)
        self.assertEqual(last["issue_numbers"], [1, 2, 3, 5, 6])

    def test_entries_marks_a_malformed_line_instead_of_raising(self):
        # A hand-edit, stray merge-conflict marker, or truncated write can
        # leave a line that isn't valid JSON at all -- _entries() must name
        # it, not crash with an uncaught json.JSONDecodeError (the exact
        # crash tools/ledger.py's _entries() had before task 238's fix).
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path, "a") as f:
            f.write("not valid json garbage\n")
        entries = sc._entries(path=self.path)
        self.assertEqual(len(entries), 2)
        self.assertTrue(entries[1]["_malformed"])
        self.assertIn("_error", entries[1])

    def test_raises_tampered_error_on_a_malformed_tip_instead_of_crashing(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path, "a") as f:
            f.write("not valid json garbage\n")
        # Pre-fix this raised an uncaught json.JSONDecodeError; it must now
        # raise the named, catchable SquareCheckTamperedError instead.
        with self.assertRaises(sc.SquareCheckTamperedError):
            sc.last_square_state(path=self.path)

    def test_entries_marks_a_valid_but_non_dict_line_as_malformed(self):
        # A line can parse cleanly with json.loads() and still not be the
        # object every entry must be (a bare number, null, list, or stray
        # string survives a hand edit or truncation as valid JSON). Pre-fix
        # this line came back unmarked and later crashed last_square_state()
        # with an uncaught AttributeError instead of being named tampering
        # (the same shape tasks 309-315 already closed in their own files).
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path, "a") as f:
            f.write("5\n")
        entries = sc._entries(path=self.path)
        self.assertEqual(len(entries), 2)
        self.assertTrue(entries[1]["_malformed"])
        self.assertIn("_error", entries[1])

    def test_raises_tampered_error_on_a_non_dict_tip_instead_of_crashing(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path, "a") as f:
            f.write("null\n")
        # Pre-fix this raised an uncaught AttributeError; it must now raise
        # the named, catchable SquareCheckTamperedError instead.
        with self.assertRaises(sc.SquareCheckTamperedError):
            sc.last_square_state(path=self.path)

    def test_a_valid_tip_after_a_malformed_earlier_line_is_unaffected(self):
        # Only the TIP matters for last_square_state's guess-refusal -- an
        # older malformed line sitting earlier in the log (already surfaced
        # by _entries(), just not at the tip) must not block a real read.
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-14T20:00:00Z", path=self.path)
        with open(self.path, "a") as f:
            f.write("not valid json garbage\n")
        state2 = sc.compute_square_state(
            ISSUES_BASE + [{"number": 6, "updated_at": "2026-07-14T21:00:00Z"}],
            PRS_NONE,
        )
        sc.record_square_check(state2, "2026-07-14T21:00:00Z", path=self.path)
        last = sc.last_square_state(path=self.path)
        self.assertEqual(last["issue_numbers"], [1, 2, 3, 5, 6])


class TestSquareDelta(_TempLogCase):
    def test_due_when_never_checked_before(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        changed, reason = sc.square_delta(state, path=self.path)
        self.assertTrue(changed)
        self.assertIn("no prior square check", reason)

    def test_not_due_when_fully_unchanged(self):
        state = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state, "2026-07-14T20:00:00Z", path=self.path)
        changed, reason = sc.square_delta(state, path=self.path)
        self.assertFalse(changed)
        self.assertIn("unchanged since 2026-07-12T06:43:35Z", reason)

    def test_due_when_issue_set_changed(self):
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-14T20:00:00Z", path=self.path)
        state2 = sc.compute_square_state(
            ISSUES_BASE + [{"number": 6, "updated_at": "2026-07-14T21:00:00Z"}],
            PRS_NONE,
        )
        changed, reason = sc.square_delta(state2, path=self.path)
        self.assertTrue(changed)
        self.assertIn("open issue set changed", reason)

    def test_due_when_pr_set_changed(self):
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-14T20:00:00Z", path=self.path)
        state2 = sc.compute_square_state(
            ISSUES_BASE, [{"number": 7, "updated_at": "2026-07-14T21:00:00Z"}]
        )
        changed, reason = sc.square_delta(state2, path=self.path)
        self.assertTrue(changed)
        self.assertIn("open PR set changed", reason)

    def test_due_when_max_updated_at_moved_with_the_same_numbers(self):
        state1 = sc.compute_square_state(ISSUES_BASE, PRS_NONE)
        sc.record_square_check(state1, "2026-07-14T20:00:00Z", path=self.path)
        commented = [dict(i) for i in ISSUES_BASE]
        commented[0]["updated_at"] = "2026-07-14T21:30:00Z"  # a new comment on #1
        state2 = sc.compute_square_state(commented, PRS_NONE)
        changed, reason = sc.square_delta(state2, path=self.path)
        self.assertTrue(changed)
        self.assertIn("activity on an existing issue/PR", reason)


if __name__ == "__main__":
    unittest.main()
