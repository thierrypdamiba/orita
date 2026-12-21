"""Tests for RECIPES/issue-closed-not-slacked/detector.py's own detection
logic -- the hundred-twenty-ninth real recipe, the Slack-side twin of
issue-closed-not-tweeted, completing the "shipped, never announced"
family's Slack leg at issue granularity alongside milestone-closed-not-
slacked and merged-pr-not-slacked.

Loaded the same way `seam_engine.recipes.load_detector` loads any recipe's
detector at runtime (`importlib.util.spec_from_file_location`), so this test
exercises the exact module a live scan would import, not a copy.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "issue-closed-not-slacked" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_issue_closed_not_slacked_test", DETECTOR_PATH)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 12, 21, 6, 0, 0, tzinfo=timezone.utc)


def _issue(number: int, closed_at: datetime | None = datetime(2026, 12, 10, 0, 0, 0, tzinfo=timezone.utc), state: str = "closed") -> "detector.ClosedIssue":
    return detector.ClosedIssue(
        number=number, title="Some closed issue", state=state, closed_at=closed_at,
        url=f"https://github.com/example/example-repo/issues/{number}",
    )


def _message(text: str, ts: datetime = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)) -> "detector.SlackMessage":
    return detector.SlackMessage(
        id="SLK-1", channel="#dev-updates", author="town-crier", text=text, ts=ts,
        url="https://example.slack.com/archives/C000/p1",
    )


class TestFindAnnouncingMessage:
    def test_a_short_number_does_not_match_inside_a_longer_number(self):
        # #12 must not be considered "announced" by a message that only
        # names the unrelated, longer #123 -- the identical collision
        # issue-closed-not-tweeted's own sibling test already guards
        # against, here via the shared seam_engine.mention_number module.
        assert detector._find_announcing_message(12, [_message("#123 shipped a batch of fixes today.")]) is None

    def test_a_number_that_is_a_prefix_of_a_longer_number_does_not_match(self):
        assert detector._find_announcing_message(1, [_message("#12 shipped a hotfix.")]) is None

    def test_an_exact_number_mention_still_matches(self):
        message = _message("#13 is live now -- read-only, same as every recipe before it.")
        assert detector._find_announcing_message(13, [message]) is message

    def test_number_mention_surrounded_by_punctuation_still_matches(self):
        message = _message("Shipped (#13)! Read the notes.")
        assert detector._find_announcing_message(13, [message]) is message

    def test_a_number_preceded_by_another_digit_does_not_match(self):
        # "112" must not be read as containing a bare "#12" mention.
        assert detector._find_announcing_message(12, [_message("Batch 112 processed clean.")]) is None


class TestComputeGapsNumberCollision:
    def test_a_short_number_issue_still_surfaces_when_only_a_longer_number_is_slacked(self):
        # The real, still-unannounced gap (#4303) must not vanish just
        # because an unrelated message mentions #43023 -- the exact trap
        # the shipped fixture's own SLK-9102 message sets.
        issues = [_issue(4303, closed_at=datetime(2026, 12, 20, 20, 0, tzinfo=timezone.utc))]
        messages = [_message("#43023 shipped a batch of fixes today.", ts=datetime(2026, 12, 20, 21, 0, tzinfo=timezone.utc))]

        surfaced, excluded = detector.compute_gaps(issues, messages, now=_NOW)

        assert excluded == []
        surfaced_slugs = {g.slug for g in surfaced}
        assert "issue-closed-not-slacked-4303" in surfaced_slugs

    def test_an_exact_number_match_still_excludes_the_issue(self):
        issues = [_issue(4302, closed_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc))]
        messages = [_message("#4302 is live now.", ts=datetime(2026, 12, 20, 11, 0, tzinfo=timezone.utc))]

        surfaced, excluded = detector.compute_gaps(issues, messages, now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "issue-slacked-4302" in excluded_slugs


class TestComputeGapsAgeGate:
    def test_a_stale_unannounced_close_scores_above_the_bar(self):
        issues = [_issue(4301, closed_at=datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc))]
        surfaced, _ = detector.compute_gaps(issues, [], now=_NOW)
        assert surfaced[0].confidence == pytest.approx(0.85)

    def test_a_fresh_unannounced_close_scores_below_the_bar(self):
        issues = [_issue(4303, closed_at=datetime(2026, 12, 20, 20, 0, tzinfo=timezone.utc))]
        surfaced, _ = detector.compute_gaps(issues, [], now=_NOW)
        assert surfaced[0].confidence == pytest.approx(0.55)

    def test_surfaced_gaps_sort_by_confidence_descending(self):
        issues = [
            _issue(4303, closed_at=datetime(2026, 12, 20, 20, 0, tzinfo=timezone.utc)),
            _issue(4301, closed_at=datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)),
        ]
        surfaced, _ = detector.compute_gaps(issues, [], now=_NOW)
        confidences = [g.confidence for g in surfaced]
        assert confidences == sorted(confidences, reverse=True)


class TestComputeGapsClosedAtGuard:
    def test_an_issue_with_no_closed_at_raises_a_named_error_not_a_bare_assertionerror(self):
        # compute_gaps() is a public function -- nothing in the type system
        # stops a caller from handing it a ClosedIssue built directly (not
        # through load_closed_issues()'s own filter) with closed_at=None.
        issue = detector.ClosedIssue(
            number=1, title="no closed_at", state="closed", closed_at=None,
            url="https://github.com/example/example-repo/issues/1",
        )
        with pytest.raises(ValueError, match="reached the surfaced-gap branch"):
            detector.compute_gaps([issue], [], now=_NOW)


class TestLoadClosedIssuesFiltersState:
    def test_load_closed_issues_excludes_open(self, tmp_path: Path):
        rows = [
            {"number": 1, "title": "closed", "state": "closed",
             "closed_at": "2026-12-10T00:00:00Z", "url": "https://example.com/1"},
            {"number": 2, "title": "still open", "state": "open",
             "closed_at": None, "url": "https://example.com/2"},
        ]
        path = tmp_path / "issues.json"
        path.write_text(json.dumps(rows))

        issues = detector.load_closed_issues(path)

        assert [i.number for i in issues] == [1]

    def test_load_closed_issues_parses_the_real_fixture(self):
        issues = detector.load_closed_issues()
        assert len(issues) > 0
        assert all(isinstance(i, detector.ClosedIssue) for i in issues)
        assert all(i.number for i in issues)

    def test_load_messages_parses_the_real_fixture(self):
        messages = detector.load_messages()
        assert len(messages) > 0
        assert all(isinstance(m, detector.SlackMessage) for m in messages)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_closed_issues_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_closed_issues(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_messages_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_messages(bad_file)


class TestRunRecipeScanAgainstShippedFixture:
    def test_elects_4301_as_the_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "issue-closed-not-slacked-4301"
        assert result["primary_gap"]["confidence"] == pytest.approx(0.85)

    def test_4303_is_weighed_in_the_tail_not_hidden_and_not_primary(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "issue-closed-not-slacked-4303" in tail_slugs

    def test_4302_is_excluded_as_already_slacked(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "issue-slacked-4302" in excluded_slugs

    def test_still_open_issues_produce_no_candidate_at_all(self):
        result = detector.run_recipe_scan(now=_NOW)
        all_slugs = (
            {result["primary_gap"]["slug"]} if result["primary_gap"] else set()
        ) | {g["slug"] for g in result["tail"]} | {g["slug"] for g in result["excluded"]}
        assert not any("-4304" in s for s in all_slugs)
