import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools import cron_health
from tools.cron_health import (
    already_escalated_for_streak,
    most_recent_scheduled_fire,
    parse_daily_cron,
    record_escalation,
    schedule_status,
    should_escalate,
)
from datetime import datetime, timezone


class _TempLogCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".jsonl")
        os.close(fd)
        os.remove(self.path)  # record_escalation must create it fresh

    def tearDown(self):
        if os.path.exists(self.path):
            os.remove(self.path)


class TestParseDailyCron(unittest.TestCase):
    def test_parses_hour_minute(self):
        self.assertEqual(parse_daily_cron("0 12 * * *"), (12, 0))
        self.assertEqual(parse_daily_cron("30 5 * * *"), (5, 30))

    def test_rejects_non_daily_cron(self):
        with self.assertRaises(ValueError):
            parse_daily_cron("0 12 * * 1")

    def test_rejects_malformed_cron(self):
        with self.assertRaises(ValueError):
            parse_daily_cron("0 12 * *")

    def test_rejects_out_of_range_hour(self):
        with self.assertRaises(ValueError):
            parse_daily_cron("0 25 * * *")


class TestMostRecentScheduledFire(unittest.TestCase):
    def test_now_after_todays_fire_time_returns_today(self):
        now = datetime(2026, 7, 14, 13, 1, tzinfo=timezone.utc)
        due = most_recent_scheduled_fire("0 12 * * *", now)
        self.assertEqual(due, datetime(2026, 7, 14, 12, 0, tzinfo=timezone.utc))

    def test_now_before_todays_fire_time_returns_yesterday(self):
        now = datetime(2026, 7, 14, 8, 0, tzinfo=timezone.utc)
        due = most_recent_scheduled_fire("0 12 * * *", now)
        self.assertEqual(due, datetime(2026, 7, 13, 12, 0, tzinfo=timezone.utc))

    def test_exactly_at_fire_time_counts_as_today(self):
        now = datetime(2026, 7, 14, 12, 0, tzinfo=timezone.utc)
        due = most_recent_scheduled_fire("0 12 * * *", now)
        self.assertEqual(due, datetime(2026, 7, 14, 12, 0, tzinfo=timezone.utc))


class TestScheduleStatus(unittest.TestCase):
    CRON = "0 12 * * *"

    def test_on_time_when_run_landed_after_due(self):
        result = schedule_status(self.CRON, "2026-07-14T12:05:00Z", "2026-07-14T13:00:00Z")
        self.assertEqual(result["status"], "on_time")
        self.assertIsNone(result["hours_late"])

    def test_prior_day_run_does_not_count_as_on_time(self):
        # This is the exact mistake this hour's own hand-check risked: one
        # total run, dated yesterday, must not read as "ran today".
        result = schedule_status(self.CRON, "2026-07-13T14:30:16Z", "2026-07-14T13:01:45Z")
        self.assertNotEqual(result["status"], "on_time")

    def test_pending_shortly_after_window_opens_with_no_run_yet(self):
        result = schedule_status(
            self.CRON, "2026-07-13T14:30:16Z", "2026-07-14T13:01:45Z", grace_hours=2.0
        )
        self.assertEqual(result["status"], "pending")
        self.assertAlmostEqual(result["hours_late"], 1.03, places=1)

    def test_overdue_well_past_grace_with_no_run(self):
        result = schedule_status(
            self.CRON, "2026-07-13T14:30:16Z", "2026-07-14T15:30:00Z", grace_hours=2.0
        )
        self.assertEqual(result["status"], "overdue")

    def test_grace_boundary_inclusive_is_pending(self):
        result = schedule_status(
            self.CRON, None, "2026-07-14T14:00:00Z", grace_hours=2.0
        )
        self.assertEqual(result["hours_late"], 2.0)
        self.assertEqual(result["status"], "pending")

    def test_grace_boundary_one_second_past_is_overdue(self):
        result = schedule_status(
            self.CRON, None, "2026-07-14T14:00:01Z", grace_hours=2.0
        )
        self.assertEqual(result["status"], "overdue")

    def test_never_run_before_window_is_pending(self):
        result = schedule_status(self.CRON, None, "2026-07-14T12:30:00Z", grace_hours=2.0)
        self.assertEqual(result["status"], "pending")

    def test_never_run_long_past_window_is_overdue(self):
        # due_at always resolves to the most recent fire (<=24h ago); use a
        # `now` just before the NEXT window opens so elapsed is ~23h59m
        # against today's fire time -- genuinely overdue, not a fresh window.
        result = schedule_status(self.CRON, None, "2026-07-15T11:59:00Z", grace_hours=2.0)
        self.assertEqual(result["status"], "overdue")


class TestShouldEscalate(unittest.TestCase):
    """Task 3199. A sustained cron-scheduling-lateness window should tell
    the Hand exactly once when it crosses the threshold -- mirrors
    tests/test_ci_watch.py's TestShouldEscalate, `schedule_status`'s own
    live dict standing in for ci_watch's recorded-entries streak since
    this module keeps no durable check log of its own."""

    CRON = "41 13 * * *"

    def test_not_due_when_on_time(self):
        status = schedule_status(self.CRON, "2026-12-21T13:41:30Z", "2026-12-21T15:00:00Z")
        due, reason = should_escalate(status, "oracle-cadence", escalation_entries=[])
        self.assertFalse(due)
        self.assertIn("not overdue", reason)

    def test_not_due_when_merely_pending(self):
        status = schedule_status(self.CRON, None, "2026-12-21T14:30:00Z", grace_hours=2.0)
        due, reason = should_escalate(status, "oracle-cadence", escalation_entries=[])
        self.assertFalse(due)
        self.assertIn("not overdue", reason)

    def test_not_due_below_threshold(self):
        status = schedule_status(self.CRON, None, "2026-12-21T18:00:00Z", grace_hours=2.0)
        self.assertEqual(status["status"], "overdue")
        due, reason = should_escalate(status, "oracle-cadence", threshold_hours=6.0, escalation_entries=[])
        self.assertFalse(due)
        self.assertIn("below 6.0h threshold", reason)

    def test_due_once_the_window_crosses_the_threshold(self):
        status = schedule_status(self.CRON, None, "2026-12-21T21:41:00Z", grace_hours=2.0)
        self.assertEqual(status["status"], "overdue")
        self.assertEqual(status["hours_late"], 8.0)
        due, reason = should_escalate(status, "oracle-cadence", threshold_hours=6.0, escalation_entries=[])
        self.assertTrue(due)
        self.assertIn("crosses 6.0h threshold", reason)

    def test_boundary_is_exact_not_off_by_one_hour(self):
        # A full minute of margin either side of the 6h mark, not one
        # second -- `schedule_status`'s own `hours_late` is rounded to 2
        # decimal places, so a 1-second gap (5.99972h) can round UP to
        # 6.00 and make an exact-second boundary test flaky against the
        # rounding itself rather than the threshold comparison.
        status_before = schedule_status(self.CRON, None, "2026-12-21T19:40:00Z", grace_hours=2.0)
        status_at = schedule_status(self.CRON, None, "2026-12-21T19:41:00Z", grace_hours=2.0)
        due_before, _ = should_escalate(status_before, "oracle-cadence", threshold_hours=6.0, escalation_entries=[])
        due_at, _ = should_escalate(status_at, "oracle-cadence", threshold_hours=6.0, escalation_entries=[])
        self.assertFalse(due_before)
        self.assertTrue(due_at)

    def test_not_due_a_second_time_for_the_same_window(self):
        status = schedule_status(self.CRON, None, "2026-12-21T21:41:00Z", grace_hours=2.0)
        prior = [
            {
                "type": "escalation",
                "workflow": "oracle-cadence",
                "due_at": status["due_at"],
                "escalated_at": "2026-12-21T20:00:00Z",
                "hours_late": 6.3,
                "threshold_hours": 6.0,
            }
        ]
        due, reason = should_escalate(status, "oracle-cadence", threshold_hours=6.0, escalation_entries=prior)
        self.assertFalse(due)
        self.assertIn("already escalated", reason)

    def test_a_fresh_window_the_next_day_gets_its_own_chance(self):
        status = schedule_status(self.CRON, None, "2026-12-22T21:41:00Z", grace_hours=2.0)
        prior = [
            {
                "type": "escalation",
                "workflow": "oracle-cadence",
                "due_at": "2026-12-21T13:41:00+00:00",
                "escalated_at": "2026-12-21T20:00:00Z",
                "hours_late": 6.3,
                "threshold_hours": 6.0,
            }
        ]
        due, reason = should_escalate(status, "oracle-cadence", threshold_hours=6.0, escalation_entries=prior)
        self.assertTrue(due)
        self.assertIn("crosses 6.0h threshold", reason)
        self.assertNotEqual(status["due_at"], prior[0]["due_at"])

    def test_default_escalation_entries_reads_the_real_log(self):
        # Exercises the `escalation_entries=None` branch (reads
        # `_escalation_entries()` off the module's own `ESCALATION_LOG`)
        # against an empty/missing file -- same as the real default call
        # shape `ritual_check.py`'s `check_cron_escalation` will use.
        status = schedule_status(self.CRON, "2026-12-21T13:41:30Z", "2026-12-21T15:00:00Z")
        due, reason = should_escalate(status, "oracle-cadence")
        self.assertFalse(due)


class TestRecordEscalation(_TempLogCase):
    def test_records_a_line_and_never_edits_a_prior_one(self):
        record_escalation("oracle-cadence", "2026-12-21T13:41:00+00:00", "2026-12-21T21:41:00Z", 8.0, path=self.path)
        with open(self.path) as f:
            before = f.readlines()
        record_escalation("seam-scan", "2026-12-21T12:23:00+00:00", "2026-12-21T22:00:00Z", 9.6, path=self.path)
        with open(self.path) as f:
            after = f.readlines()
        self.assertEqual(after[0], before[0])
        self.assertEqual(len(after), 2)

    def test_already_escalated_for_streak_reads_the_written_entry_back(self):
        record_escalation("oracle-cadence", "2026-12-21T13:41:00+00:00", "2026-12-21T21:41:00Z", 8.0, path=self.path)
        entries = cron_health._escalation_entries(path=self.path)
        self.assertTrue(already_escalated_for_streak(entries, "oracle-cadence", "2026-12-21T13:41:00+00:00"))
        self.assertFalse(already_escalated_for_streak(entries, "oracle-cadence", "2026-12-22T13:41:00+00:00"))
        self.assertFalse(already_escalated_for_streak(entries, "seam-scan", "2026-12-21T13:41:00+00:00"))

    def test_omitted_threshold_defaults_to_the_6h_tier(self):
        record_escalation("oracle-cadence", "2026-12-21T13:41:00+00:00", "2026-12-21T21:41:00Z", 8.0, path=self.path)
        entry = cron_health._escalation_entries(path=self.path)[0]
        self.assertEqual(entry["threshold_hours"], 6.0)

    def test_malformed_escalation_log_line_raises_instead_of_guessing(self):
        with open(self.path, "w") as f:
            f.write('{"type": "escalation", broken <<<< not json\n')
        entries = cron_health._escalation_entries(path=self.path)
        with self.assertRaises(cron_health.CronHealthTamperedError):
            already_escalated_for_streak(entries, "oracle-cadence", "2026-12-21T13:41:00+00:00")


class ShouldEscalateCliCase(unittest.TestCase):
    def test_should_escalate_cli_reports_due(self):
        import subprocess

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        result = subprocess.run(
            [
                sys.executable,
                os.path.join(root, "tools", "cron_health.py"),
                "should-escalate",
                "oracle-cadence",
                "41 13 * * *",
                "-",
                "2026-12-21T21:41:00Z",
                "6.0",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        # The CLI reads the real ESCALATION_LOG, not a temp one -- this
        # proves the subcommand parses its args and runs end to end
        # without crashing (mirrors test_ci_watch.py's identical note),
        # not which real tier this hour's live log happens to hold.
        self.assertEqual(result.returncode, 0, result)
        self.assertIn('"due":', result.stdout)
        self.assertIn('"reason":', result.stdout)

    def test_should_escalate_with_too_few_args_names_the_problem(self):
        import subprocess

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        result = subprocess.run(
            [sys.executable, os.path.join(root, "tools", "cron_health.py"), "should-escalate", "oracle-cadence"],
            cwd=root,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: cron_health.py should-escalate", result.stdout)


if __name__ == "__main__":
    unittest.main()
