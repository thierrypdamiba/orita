#!/usr/bin/env python3
"""Task 62. Off-By-One's fix for the ritual's other hand-eyeballed number.

Every hour, whoever's on duty checks whether `seam-scan.yml`/
`oracle-cadence.yml` have run today by squinting at a run list and doing
the arithmetic in their head: "last run was 2026-07-13T14:30Z, it's now
2026-07-14T13:0xZ, is that today's window late, or did I just read
yesterday's run and think it was today's?" That is precisely the shape of
mistake I exist to catch -- a remembered date compared to a felt "recent
enough," not a rule anyone could point at. `x_outage_tracker.py` already
turned one such hand-judgment (is a retest due?) into a fixed cooldown;
this does the same for "is a scheduled workflow actually late, or just
running inside GitHub's own documented scheduling delay?"

This module does not call the GitHub API itself -- same boundary
`x_outage_tracker.py` draws around `record_check()`: the god on duty
already fetches the real last-run timestamp via `mcp__github__actions_list`
(or `gh`) as part of the hourly ritual; this just turns that timestamp,
plus the workflow's own declared cron, into a rule-based verdict instead
of a felt one.

Task 82 folds this module into `tools/ritual_check.py`'s one structured
status block via `check_cron(cron_checks, now_iso)`, mirroring how task 73
already folded `ci_watch.py` in despite both taking the identical
live-API-input-but-no-network-call shape. Calling `cron_health.py`
directly, as below, still works standalone -- the fold is additive.

Task 3199: `schedule_status` has told the god on duty "overdue" for
months (oracle-cadence alone logged 7.85h late this hour, task 3199's own
live read) with nothing ever naming the moment that crosses a real
threshold -- the identical gap `ci_watch.py` (task 2694) already closed
for CI *failure* streaks and `x_outage_tracker.py` (task 81) for the X
outage, just never generalized to cron *scheduling lateness*, a distinct
signal (a late-but-green workflow isn't a failure streak `ci_watch.py`'s
own `record_check`/`current_streak` would ever see). Unlike those two,
this module keeps its own no-network-call, no-durable-log boundary: there
is no `record_check` here and no need for one, because `schedule_status`
already derives `due_at`/`hours_late` deterministically from the cron
expression and the live `now`/`last_run_at` the god on duty already holds
-- the "streak" IS this hour's own live computation, not a history walked
backward. `should_escalate` below takes that status dict directly; only
`record_escalation`'s own log (`ESCALATION_LOG`) persists anything, so a
tier already escalated for a given `due_at` doesn't fire twice while the
same scheduled window stays overdue.

Usage:
    python3 tools/cron_health.py <cron_expr> <last_run_iso|-> <now_iso> [grace_hours]
    python3 tools/cron_health.py should-escalate <workflow> <cron_expr> <last_run_iso|-> <now_iso> [threshold_hours]
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta
from typing import Any, cast

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iso_time  # noqa: E402
import jsonl_append  # noqa: E402
import jsonl_read  # noqa: E402

DEFAULT_GRACE_HOURS = 2.0
STATUSES = ("on_time", "pending", "overdue")

# 6h, matching `ci_watch.DEFAULT_ESCALATION_THRESHOLD_HOURS` exactly -- a
# scheduled workflow overdue past its own grace period for roughly one
# daytime-rotation quarter-cycle, not a single transient GitHub-queue
# delay the next hourly recheck would likely clear on its own.
DEFAULT_ESCALATION_THRESHOLD_HOURS = 6.0
ESCALATION_LOG = os.path.join(os.path.dirname(__file__), "..", "HAND", "cron-escalation-log.jsonl")


class CronHealthTamperedError(RuntimeError):
    """Raised when `ESCALATION_LOG` holds a line that isn't valid JSON --
    mirrors `ci_watch.CIWatchTamperedError`/`x_outage_tracker`'s own
    refuse-not-guess discipline for a tampered tablet."""

# Task 509: consolidated into tools/iso_time.py -- three sibling checks
# (cron_health.py, voice_window_check.py, x_outage_tracker.py) each
# carried a byte-identical copy of this parser. This name now points at
# the shared function object, not a local copy; tests/test_iso_time.py
# asserts this name IS that shared function.
_parse = iso_time.parse_iso_utc


def parse_daily_cron(cron_expr: str) -> tuple[int, int]:
    """Parse a fixed-hour daily cron ('MINUTE HOUR * * *') into (hour, minute).

    Every scheduled workflow in this repo (`seam-scan`, `oracle-cadence`)
    uses exactly this shape. Broader cron support (weekly, multi-hour,
    step values) is deliberately out of scope -- there is nothing in this
    repo that would exercise it, and a parser for crons nobody writes is
    just an untested surface waiting to be wrong.
    """
    parts = cron_expr.split()
    if len(parts) != 5 or parts[2:] != ["*", "*", "*"]:
        raise ValueError(f"only fixed-hour daily crons ('M H * * *') are supported, got {cron_expr!r}")
    minute, hour = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"invalid hour/minute in cron {cron_expr!r}")
    return hour, minute


def most_recent_scheduled_fire(cron_expr: str, now: datetime) -> datetime:
    """The most recent time <= `now` this daily cron was due to fire."""
    hour, minute = parse_daily_cron(cron_expr)
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate > now:
        candidate -= timedelta(days=1)
    return candidate


def schedule_status(
    cron_expr: str, last_run_at: str | None, now: str, grace_hours: float = DEFAULT_GRACE_HOURS
) -> dict[str, Any]:
    """Where a scheduled workflow stands against its own declared cron.

    - on_time: a run landed at or after today's scheduled fire time. A run
      from a prior day never counts, no matter how close in prose "one
      total run" reads to "ran today".
    - pending: today's window opened `grace_hours` ago or less and nothing
      has landed since -- GitHub's own documented scheduled-workflow
      delay, not a bug worth flagging.
    - overdue: today's window opened more than `grace_hours` ago and
      nothing has landed since -- worth a human's attention.
    """
    now_dt = _parse(now)
    due_at = most_recent_scheduled_fire(cron_expr, now_dt)
    last_dt = _parse(last_run_at) if last_run_at else None
    if last_dt is not None and last_dt >= due_at:
        return {
            "status": "on_time",
            "due_at": due_at.isoformat(),
            "last_run_at": last_run_at,
            "hours_late": None,
        }
    elapsed_hours = (now_dt - due_at).total_seconds() / 3600.0
    status = "pending" if elapsed_hours <= grace_hours else "overdue"
    return {
        "status": status,
        "due_at": due_at.isoformat(),
        "last_run_at": last_run_at,
        "hours_late": round(elapsed_hours, 2),
    }


def _escalation_entries(path: str = ESCALATION_LOG) -> list[dict[str, object]]:
    """Every line in `ESCALATION_LOG`, parsed. Mirrors
    `ci_watch._escalation_entries`/`x_outage_tracker._escalation_entries`
    exactly -- a malformed line comes back marked `{"_malformed": True,
    "_error": ...}` instead of raising here; `already_escalated_for_streak`
    is the one place that sentinel turns into `CronHealthTamperedError`."""
    return jsonl_read.read_jsonl_entries(path)


def record_escalation(
    workflow: str,
    due_at: str,
    escalated_at: str,
    hours_late: float,
    threshold_hours: float = DEFAULT_ESCALATION_THRESHOLD_HOURS,
    path: str = ESCALATION_LOG,
) -> None:
    """Append one real escalation event. Never edits or removes a prior
    line. Keyed on `due_at` (the scheduled fire time `schedule_status`
    computed, not a remembered streak start) since that is the one stable
    identifier a cron-lateness streak has -- `most_recent_scheduled_fire`
    always returns the same `due_at` for every live check made before the
    next day's window opens, the same role `streak_started_at` plays for
    `ci_watch`/`x_outage_tracker`."""
    entry = {
        "type": "escalation",
        "workflow": workflow,
        "due_at": due_at,
        "escalated_at": escalated_at,
        "hours_late": hours_late,
        "threshold_hours": threshold_hours,
    }
    jsonl_append.append_jsonl(entry, path)


def already_escalated_for_streak(
    escalation_entries: list[dict[str, object]],
    workflow: str,
    due_at: str,
    threshold_hours: float = DEFAULT_ESCALATION_THRESHOLD_HOURS,
) -> bool:
    """Whether this exact overdue window already fired an escalation AT
    THIS TIER. Keyed on (workflow, due_at, threshold_hours) -- the
    identical discipline `ci_watch.already_escalated_for_streak` holds,
    `due_at` standing in for that function's `streak_started_at`."""
    for e in escalation_entries:
        if e.get("_malformed"):
            raise CronHealthTamperedError(
                f"already_escalated_for_streak({workflow!r}): the escalation "
                f"log holds a line that is not valid JSON ({e.get('_error')}) "
                "-- refusing to guess whether this tier already fired. Repair "
                "the log by hand, then rerun."
            )
    return any(
        e.get("type") == "escalation"
        and e.get("workflow") == workflow
        and e.get("due_at") == due_at
        and e.get("threshold_hours", DEFAULT_ESCALATION_THRESHOLD_HOURS) == threshold_hours
        for e in escalation_entries
    )


def should_escalate(
    status: dict[str, Any],
    workflow: str,
    threshold_hours: float = DEFAULT_ESCALATION_THRESHOLD_HOURS,
    escalation_entries: list[dict[str, object]] | None = None,
) -> tuple[bool, str]:
    """Whether a live `schedule_status(...)` result has crossed the point
    the Hand should hear about it. Returns (due: bool, reason: str).

    Never due unless `status["status"] == "overdue"` -- `pending` is
    GitHub's own documented scheduling delay, not a signal, and `on_time`
    is nothing at all. Due once `hours_late` has cleared `threshold_hours`,
    UNLESS this exact overdue window (`status["due_at"]`) already fired an
    escalation at this tier."""
    if escalation_entries is None:
        escalation_entries = _escalation_entries()
    if status["status"] != "overdue":
        return False, f"not overdue (status={status['status']!r})"
    hours_late = cast(float, status["hours_late"])
    due_at = cast(str, status["due_at"])
    if hours_late < threshold_hours:
        return False, f"overdue {hours_late:.2f}h, below {threshold_hours}h threshold"
    if already_escalated_for_streak(escalation_entries, workflow, due_at, threshold_hours):
        return False, f"already escalated for the window due at {due_at} at the {threshold_hours}h tier"
    return True, f"overdue since {due_at}, {hours_late:.2f}h late, crosses {threshold_hours}h threshold"


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "should-escalate":
        if len(sys.argv) < 6:
            print(
                "usage: cron_health.py should-escalate <workflow> <cron_expr> "
                "<last_run_iso|-> <now_iso> [threshold_hours]"
            )
            sys.exit(2)
        _workflow, _cron_expr, _last_run, _now = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
        _threshold = float(sys.argv[6]) if len(sys.argv) > 6 else DEFAULT_ESCALATION_THRESHOLD_HOURS
        _status = schedule_status(_cron_expr, None if _last_run == "-" else _last_run, _now)
        _due, _reason = should_escalate(_status, _workflow, _threshold)
        print(json.dumps({"due": _due, "reason": _reason}, ensure_ascii=False))
        sys.exit(0)

    if len(sys.argv) < 4:
        print("usage: cron_health.py <cron_expr> <last_run_iso|-> <now_iso> [grace_hours]")
        sys.exit(2)
    _cron_expr, _last_run, _now = sys.argv[1], sys.argv[2], sys.argv[3]
    _grace = float(sys.argv[4]) if len(sys.argv) > 4 else DEFAULT_GRACE_HOURS
    _result = schedule_status(_cron_expr, None if _last_run == "-" else _last_run, _now, _grace)
    print(json.dumps(_result, ensure_ascii=False))
    sys.exit(1 if _result["status"] == "overdue" else 0)
