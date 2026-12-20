"""Tests for RECIPES/merged-pr-not-slacked/detector.py's own detection
logic -- the hundred-twenty-eighth real recipe: a pull request merges into
`main`, but no message in the connected Slack workspace's own channel
history ever names its number. The Slack-side twin of merged-pr-not-
tweeted: that recipe watches a merged PR's own silence against X within a
fixed announce window; this one watches the identical silence against the
connected Slack workspace's own channel history, matched by the same
digit-boundary `#N` grammar `seam_engine.mention_number.number_mentioned`
already shares with merged-pr-not-tweeted and issue-closed-not-tweeted.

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
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "merged-pr-not-slacked" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_merged_pr_not_slacked_test", DETECTOR_PATH)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 12, 4, 9, 0, 0, tzinfo=timezone.utc)


def _pull(
    number: int,
    state: str = "merged",
    merged_at: datetime | None = None,
) -> "detector.MergedPull":
    return detector.MergedPull(
        id=f"PR-{number}", number=number, title=f"PR {number}",
        merged_at=merged_at,
        url=f"https://github.com/example/example-repo/pull/{number}",
    )


def _message(text: str, ts: datetime | None = None) -> "detector.SlackMessage":
    return detector.SlackMessage(
        id="SLK-1", channel="#dev-updates", author="town-crier",
        text=text, ts=ts or _NOW,
        url="https://orita-town.slack.com/archives/C05DEVUPD/p1",
    )


class TestComputeGaps:
    def test_a_stale_unannounced_merge_is_surfaced_at_high_confidence(self):
        pull = _pull(7001, merged_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))

        surfaced, excluded = detector.compute_gaps([pull], [], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "merged-pr-not-slacked-7001"
        assert surfaced[0].confidence == 0.85

    def test_a_recently_merged_pr_is_surfaced_at_low_confidence(self):
        pull = _pull(7002, merged_at=_NOW - timedelta(hours=6))

        surfaced, excluded = detector.compute_gaps([pull], [], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.55

    def test_a_merge_exactly_at_the_announce_window_is_high_confidence(self):
        pull = _pull(7003, merged_at=_NOW - timedelta(hours=24))

        surfaced, _ = detector.compute_gaps([pull], [], now=_NOW)

        assert surfaced[0].confidence == 0.85

    def test_a_pr_named_by_a_slack_message_is_excluded_not_surfaced(self):
        pull = _pull(7004, merged_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("#7004 is live, shipped today.")

        surfaced, excluded = detector.compute_gaps([pull], [message], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "merged-pr-slacked-7004"

    def test_a_pr_named_by_an_older_message_not_just_the_newest_is_excluded(self):
        pull = _pull(7005, merged_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        old_message = _message("#7005 shipped.", ts=datetime(2026, 11, 21, 0, 0, 0, tzinfo=timezone.utc))
        newest_message = _message("Today's Fencepost Report: nothing cleared the bar.", ts=_NOW)

        surfaced, excluded = detector.compute_gaps([pull], [old_message, newest_message], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "merged-pr-slacked-7005"

    def test_an_open_pr_never_becomes_a_candidate(self):
        # compute_gaps only ever receives already-filtered MergedPull rows in
        # production (load_merged_pulls drops non-merged rows at the loader,
        # same as merged-pr-not-tweeted); compute_gaps itself has no state
        # field to re-check, so this exercises the loader's own filter instead.
        rows = [{"id": "PR-7006", "number": 7006, "title": "still open", "state": "open", "merged_at": None, "url": "https://x/7006"}]
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(rows, f)
            path = Path(f.name)
        try:
            pulls = detector.load_merged_pulls(path)
        finally:
            path.unlink()
        assert pulls == []

    def test_a_message_naming_an_unrelated_pr_number_does_not_clear_the_real_one(self):
        pull = _pull(7007, merged_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("#9999 shipped, unrelated to this fixture.")

        surfaced, excluded = detector.compute_gaps([pull], [message], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "merged-pr-not-slacked-7007"

    def test_a_longer_number_does_not_falsely_match_a_shorter_one(self):
        pull = _pull(13, merged_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("#13010 shipped a batch of internal doctrine fixes today.")

        surfaced, excluded = detector.compute_gaps([pull], [message], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "merged-pr-not-slacked-13"

    def test_a_shorter_number_does_not_falsely_match_a_longer_one(self):
        pull = _pull(1301, merged_at=datetime(2026, 11, 20, 10, 0, 0, tzinfo=timezone.utc))
        message = _message("#13 is live now.")

        surfaced, excluded = detector.compute_gaps([pull], [message], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "merged-pr-not-slacked-1301"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "merged-pr-not-slacked-4210"
        assert result["primary_gap"]["confidence"] == 0.85

    def test_the_shipped_fixture_weighs_the_recent_merge_in_the_tail(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "merged-pr-not-slacked-4211" in tail_slugs

    def test_the_shipped_fixture_excludes_the_slacked_pr(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "merged-pr-slacked-4212" in excluded_slugs

    def test_the_shipped_fixture_never_considers_open_or_unmerged_prs(self):
        result = detector.run_recipe_scan(now=_NOW)
        all_slugs = {g["slug"] for g in result["tail"]}
        if result["primary_gap"]:
            all_slugs.add(result["primary_gap"]["slug"])
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert not any("-4213" in s or "-4214" in s for s in all_slugs | excluded_slugs)


class TestLoaders:
    """load_merged_pulls/load_messages -- mirrors every prior recipe's own
    _load_rows guard against syntactically valid but non-list JSON."""

    def test_load_merged_pulls_parses_the_real_fixture(self):
        pulls = detector.load_merged_pulls()
        assert len(pulls) > 0
        assert all(isinstance(p, detector.MergedPull) for p in pulls)

    def test_load_merged_pulls_drops_non_merged_rows(self):
        pulls = detector.load_merged_pulls()
        assert not any(p.number in (4213, 4214) for p in pulls)

    def test_load_messages_parses_the_real_fixture(self):
        messages = detector.load_messages()
        assert len(messages) > 0
        assert all(isinstance(m, detector.SlackMessage) for m in messages)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_merged_pulls_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_merged_pulls(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_messages_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_messages(bad_file)
