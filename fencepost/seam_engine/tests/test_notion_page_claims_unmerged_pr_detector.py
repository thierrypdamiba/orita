"""Tests for RECIPES/notion-page-claims-unmerged-pr/detector.py's own
detection logic -- the hundred-seventeenth real recipe, and the PR-side
twin of notion-page-claims-unfixed-issue: a Notion page invokes a real
ships/includes/merges/via claim against a pull request, but the PR
never actually merged.

Loaded the same way `seam_engine.recipes.load_detector` loads any recipe's
detector at runtime (`importlib.util.spec_from_file_location`), so this test
exercises the exact module a live scan would import, not a copy -- same
discipline as `test_notion_page_claims_unfixed_issue_detector.py` and
`test_slack_message_claims_unmerged_pr_detector.py`.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "notion-page-claims-unmerged-pr" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_notion_page_claims_unmerged_pr_test", DETECTOR_PATH)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 7, 29, 12, 0, 0, tzinfo=timezone.utc)


def _page(pid: str, text: str, last_edited_at: datetime, *, title: str = "Untitled page") -> "detector.NotionPage":
    return detector.NotionPage(
        id=pid, title=title, author="some-teammate", text=text,
        last_edited_at=last_edited_at,
        url=f"https://www.notion.so/orita-town/page-{pid}",
    )


def _pull(number: int, *, state: str = "open", merged: bool = False) -> "detector.PullRequest":
    return detector.PullRequest(
        number=number, title=f"PR {number}", state=state, merged=merged,
        url=f"https://github.com/example/example-repo/pull/{number}",
    )


class TestClaimedPrNumbers:
    def test_ships_hash_n(self):
        assert detector._claimed_pr_numbers("Ships #2201.") == [2201]

    def test_includes_hash_n(self):
        assert detector._claimed_pr_numbers("Includes #2203 this time.") == [2203]

    def test_merges_hash_n(self):
        assert detector._claimed_pr_numbers("Merges #2202.") == [2202]

    def test_via_hash_n(self):
        assert detector._claimed_pr_numbers("Shipped via #2204.") == [2204]

    def test_case_insensitive(self):
        assert detector._claimed_pr_numbers("SHIPS #2205.") == [2205]

    def test_bare_hash_n_with_no_claim_verb_is_never_extracted(self):
        assert detector._claimed_pr_numbers("See #2207 for background.") == []

    def test_negated_claim_is_not_extracted(self):
        assert detector._claimed_pr_numbers("Does not ship #2999 yet.") == []

    def test_negated_claim_does_not_swallow_a_later_genuine_claim(self):
        assert detector._claimed_pr_numbers(
            "Does not ship #2999 yet, still waiting; genuinely merges #2204 though."
        ) == [2204]

    def test_multiple_claims_in_one_page(self):
        assert detector._claimed_pr_numbers("Ships #2201. Merges #2202.") == [2201, 2202]

    def test_duplicate_claim_in_one_page_is_not_deduplicated_at_extraction(self):
        # De-duplication happens in compute_gaps, not here -- this function
        # is a pure extraction, faithfully reporting every match.
        assert detector._claimed_pr_numbers("Ships #2201 and via #2201 again.") == [2201, 2201]


class TestConfidenceFor:
    def test_a_page_touched_recently_scores_the_lower_bar(self):
        edited = _NOW - timedelta(hours=2)
        assert detector._confidence_for(edited, now=_NOW) == 0.55

    def test_a_page_untouched_for_a_full_day_scores_the_higher_bar(self):
        edited = _NOW - timedelta(hours=72)
        assert detector._confidence_for(edited, now=_NOW) == 0.85

    def test_exactly_the_grace_window_boundary_scores_the_higher_bar(self):
        edited = _NOW - timedelta(hours=24)
        assert detector._confidence_for(edited, now=_NOW) == 0.85

    def test_just_under_the_grace_window_scores_the_lower_bar(self):
        edited = _NOW - timedelta(hours=24) + timedelta(seconds=1)
        assert detector._confidence_for(edited, now=_NOW) == 0.55

    def test_grace_window_constant_is_twenty_four_hours(self):
        assert detector._EDIT_GRACE_WINDOW_HOURS == 24.0


class TestComputeGaps:
    def test_a_stale_unmerged_claim_is_surfaced_at_high_confidence(self):
        page = _page("p1", "Ships #2201.", _NOW - timedelta(hours=50))
        pull = _pull(2201, state="open", merged=False)

        surfaced, excluded = detector.compute_gaps([page], [pull], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-unmerged-pr-p1-2201"
        assert surfaced[0].confidence == 0.85

    def test_a_fresh_unmerged_claim_is_surfaced_at_low_confidence(self):
        page = _page("p2", "Includes #2203.", _NOW - timedelta(hours=4))
        pull = _pull(2203, state="open", merged=False)

        surfaced, excluded = detector.compute_gaps([page], [pull], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.55

    def test_a_merged_claimed_pr_is_excluded_not_surfaced(self):
        page = _page("p3", "Merges #2202.", _NOW - timedelta(hours=50))
        pull = _pull(2202, state="closed", merged=True)

        surfaced, excluded = detector.compute_gaps([page], [pull], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claim-true-p3-2202" in excluded_slugs

    def test_a_closed_but_unmerged_claimed_pr_is_surfaced(self):
        # Closed-without-merging still disagrees with a "shipped it" claim
        # -- merged is the only truth that excludes, not state alone.
        page = _page("p3b", "Ships #2210.", _NOW - timedelta(hours=50))
        pull = _pull(2210, state="closed", merged=False)

        surfaced, excluded = detector.compute_gaps([page], [pull], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-unmerged-pr-p3b-2210"

    def test_a_claim_naming_a_pr_that_does_not_exist_is_excluded_not_surfaced(self):
        page = _page("p4", "Via #2999 today.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claimed-pr-not-found-p4-2999" in excluded_slugs

    def test_a_page_with_no_claim_phrase_produces_no_candidate_at_all(self):
        page = _page("p5", "Housekeeping only, see #2207 for background.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-p5"

    def test_a_negated_claim_produces_no_candidate_for_that_number(self):
        page = _page("p6", "Does not ship #2999 yet.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-p6"

    def test_a_negated_claim_does_not_hide_a_later_genuine_claim_on_the_same_page(self):
        page = _page(
            "p7",
            "Does not ship #2999 yet, still waiting; genuinely merges #2204 though.",
            _NOW - timedelta(hours=50),
        )
        pull = _pull(2204, state="open", merged=False)

        surfaced, excluded = detector.compute_gaps([page], [pull], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-unmerged-pr-p7-2204"

    def test_a_duplicate_claim_in_one_page_produces_one_candidate_not_two(self):
        page = _page("p8", "Ships #2201 and via #2201 again.", _NOW - timedelta(hours=50))
        pull = _pull(2201, state="open", merged=False)

        surfaced, excluded = detector.compute_gaps([page], [pull], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-unmerged-pr-p8-2201"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "notion-page-claims-unmerged-pr-NTN-C-9201-2201"
        assert result["primary_gap"]["confidence"] == 0.85

    def test_the_shipped_fixture_weighs_two_fresh_claims_in_the_tail(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "notion-page-claims-unmerged-pr-NTN-C-9202-2203" in tail_slugs
        assert "notion-page-claims-unmerged-pr-NTN-C-9206-2204" in tail_slugs

    def test_the_shipped_fixture_excludes_the_true_claim_and_the_not_found_and_no_claim_pages(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "claim-true-NTN-C-9203-2202" in excluded_slugs
        assert "claimed-pr-not-found-NTN-C-9204-2999" in excluded_slugs
        assert "no-claim-phrase-NTN-C-9205" in excluded_slugs

    def test_the_shipped_fixture_returns_the_promised_output_shape(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert set(result.keys()) == {
            "generated_at", "source", "confidence_bar", "separation_margin",
            "primary_gap", "tail", "excluded",
        }
        assert result["source"] == "fixture"


class TestLoaders:
    """load_pages/load_pulls -- mirrors every prior recipe's own
    _load_rows guard against syntactically valid but non-list JSON."""

    def test_load_pages_parses_the_real_fixture(self):
        pages = detector.load_pages()
        assert len(pages) > 0
        assert all(isinstance(p, detector.NotionPage) for p in pages)

    def test_load_pulls_parses_the_real_fixture(self):
        pulls = detector.load_pulls()
        assert len(pulls) > 0
        assert all(isinstance(p, detector.PullRequest) for p in pulls)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_pages_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_pages(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_pulls_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_pulls(bad_file)
