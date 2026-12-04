"""Tests for RECIPES/milestone-closed-not-slacked/detector.py's own
detection logic -- the hundred-twentieth real recipe: a milestone closed,
but no Slack channel message ever named it. The Slack-side twin of
milestone-closed-not-tweeted: that recipe watches a milestone's own
silence within a fixed announce window against X; this one watches the
identical silence against the connected Slack workspace's own channel
history, matched by the same "milestone #N" claim phrase.

Loaded the same way `seam_engine.recipes.load_detector` loads any recipe's
detector at runtime (`importlib.util.spec_from_file_location`), so this
test exercises the exact module a live scan would import, not a copy.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "milestone-closed-not-slacked" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_milestone_closed_not_slacked_test", DETECTOR_PATH)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 12, 4, 9, 0, 0, tzinfo=timezone.utc)


def _milestone(
    number: int,
    state: str = "closed",
    closed_at: datetime | None = None,
) -> "detector.Milestone":
    return detector.Milestone(
        number=number, title=f"Milestone {number}", state=state,
        closed_at=closed_at,
        url=f"https://github.com/example/example-repo/milestone/{number}",
    )


def _message(text: str, ts: datetime | None = None) -> "detector.SlackMessage":
    return detector.SlackMessage(
        id="SLK-1", channel="#dev-updates", author="town-crier",
        text=text, ts=ts or _NOW,
        url="https://orita-town.slack.com/archives/C05DEVUPD/p1",
    )


class TestComputeGaps:
    def test_a_stale_unannounced_close_is_surfaced_at_high_confidence(self):
        milestone = _milestone(6001, closed_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))

        surfaced, excluded = detector.compute_gaps([milestone], [], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "milestone-closed-not-slacked-6001"
        assert surfaced[0].confidence == 0.85

    def test_a_recently_closed_milestone_is_surfaced_at_low_confidence(self):
        milestone = _milestone(6002, closed_at=_NOW - timedelta(hours=6))

        surfaced, excluded = detector.compute_gaps([milestone], [], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.55

    def test_a_close_exactly_at_the_announce_window_is_high_confidence(self):
        milestone = _milestone(6003, closed_at=_NOW - timedelta(hours=24))

        surfaced, _ = detector.compute_gaps([milestone], [], now=_NOW)

        assert surfaced[0].confidence == 0.85

    def test_a_milestone_named_by_a_slack_message_is_excluded_not_surfaced(self):
        milestone = _milestone(6004, closed_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("Milestone #6004 is done and nothing else.")

        surfaced, excluded = detector.compute_gaps([milestone], [message], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "milestone-slacked-6004"

    def test_a_milestone_named_by_an_older_message_not_just_the_newest_is_excluded(self):
        milestone = _milestone(6005, closed_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        old_message = _message("Milestone #6005 shipped.", ts=datetime(2026, 11, 21, 0, 0, 0, tzinfo=timezone.utc))
        newest_message = _message("Today's Fencepost Report: nothing cleared the bar.", ts=_NOW)

        surfaced, excluded = detector.compute_gaps([milestone], [old_message, newest_message], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "milestone-slacked-6005"

    def test_a_still_open_milestone_is_excluded_not_surfaced(self):
        milestone = _milestone(6006, state="open", closed_at=None)

        surfaced, excluded = detector.compute_gaps([milestone], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "milestone-not-closed-6006"

    def test_a_closed_milestone_with_no_timestamp_is_excluded_as_malformed_not_still_open(self):
        milestone = _milestone(6007, state="closed", closed_at=None)

        surfaced, excluded = detector.compute_gaps([milestone], [], now=_NOW)

        assert surfaced == []
        candidate = excluded[0]
        assert candidate.slug == "milestone-closed-no-timestamp-6007"
        assert "is still open" not in candidate.headline
        assert "malformed" in candidate.detail

    def test_a_message_naming_an_unrelated_milestone_number_does_not_clear_the_real_one(self):
        milestone = _milestone(6008, closed_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("Milestone #9999 shipped, unrelated to this fixture.")

        surfaced, excluded = detector.compute_gaps([milestone], [message], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "milestone-closed-not-slacked-6008"

    def test_a_bare_hash_mention_with_no_milestone_word_does_not_clear_it(self):
        milestone = _milestone(6009, closed_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("Check out #6009 for background context.")

        surfaced, excluded = detector.compute_gaps([milestone], [message], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "milestone-closed-not-slacked-6009"

    def test_the_claim_phrase_is_case_insensitive(self):
        milestone = _milestone(6010, closed_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("MILESTONE #6010 is done.")

        surfaced, excluded = detector.compute_gaps([milestone], [message], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "milestone-slacked-6010"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "milestone-closed-not-slacked-4201"
        assert result["primary_gap"]["confidence"] == 0.85

    def test_the_shipped_fixture_weighs_the_recent_close_in_the_tail(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "milestone-closed-not-slacked-4202" in tail_slugs

    def test_the_shipped_fixture_excludes_the_slacked_and_open_milestones(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "milestone-slacked-4203" in excluded_slugs
        assert "milestone-not-closed-4204" in excluded_slugs

    def test_the_shipped_fixture_never_considers_4203_4204_as_candidates(self):
        result = detector.run_recipe_scan(now=_NOW)
        all_slugs = {g["slug"] for g in result["tail"]}
        if result["primary_gap"]:
            all_slugs.add(result["primary_gap"]["slug"])
        assert not any("-4203" in s or "-4204" in s for s in all_slugs)


class TestLoaders:
    """load_milestones/load_messages -- mirrors every prior recipe's own
    _load_rows guard against syntactically valid but non-list JSON."""

    def test_load_milestones_parses_the_real_fixture(self):
        milestones = detector.load_milestones()
        assert len(milestones) > 0
        assert all(isinstance(m, detector.Milestone) for m in milestones)

    def test_load_messages_parses_the_real_fixture(self):
        messages = detector.load_messages()
        assert len(messages) > 0
        assert all(isinstance(m, detector.SlackMessage) for m in messages)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_milestones_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_milestones(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_messages_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_messages(bad_file)
