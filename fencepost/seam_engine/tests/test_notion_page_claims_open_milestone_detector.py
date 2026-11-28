"""Tests for RECIPES/notion-page-claims-open-milestone/detector.py's own
detection logic -- the hundred-nineteenth real recipe, and the fifth
Notion leg of the claims-* grid: a Notion page's own title+body text
invokes a real 'milestone #N' claim phrase naming a milestone that DOES
exist, but is still open. The Notion-side twin of
test_calendar_event_claims_open_milestone_detector.py and
test_email_claims_open_milestone_detector.py.

Loaded the same way `seam_engine.recipes.load_detector` loads any recipe's
detector at runtime (`importlib.util.spec_from_file_location`), so this test
exercises the exact module a live scan would import, not a copy.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "notion-page-claims-open-milestone" / "detector.py"

_spec = importlib.util.spec_from_file_location(
    "seam_engine._recipe_notion_page_claims_open_milestone_test", DETECTOR_PATH
)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)


def _page(pid: str, text: str, last_edited_at: datetime, *, title: str = "Untitled page") -> "detector.NotionPage":
    return detector.NotionPage(
        id=pid, title=title, author="some-teammate", text=text,
        last_edited_at=last_edited_at,
        url=f"https://www.notion.so/orita-town/page-{pid}",
    )


def _milestone(number: int, state: str = "open") -> "detector.Milestone":
    return detector.Milestone(
        number=number, title=f"Milestone {number}", state=state,
        url=f"https://github.com/example/example-repo/milestone/{number}",
    )


class TestComputeGaps:
    def test_a_stale_open_claim_is_surfaced_at_high_confidence(self):
        page = _page("P-1", "milestone #4801 shipped.", _NOW - timedelta(hours=50))
        milestone = _milestone(4801, state="open")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-open-milestone-P-1-4801"
        assert surfaced[0].confidence == 0.85

    def test_a_fresh_open_claim_is_surfaced_at_low_confidence(self):
        page = _page("P-2", "milestone #4803 done.", _NOW - timedelta(hours=4))
        milestone = _milestone(4803, state="open")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.5

    def test_a_closed_claimed_milestone_is_excluded_not_surfaced(self):
        page = _page("P-3", "milestone #4802 wrapped up.", _NOW - timedelta(hours=50))
        milestone = _milestone(4802, state="closed")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claim-true-P-3-4802" in excluded_slugs

    def test_a_claim_naming_a_milestone_that_does_not_exist_is_excluded_not_surfaced(self):
        page = _page("P-4", "milestone #4999 shipped today.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claimed-milestone-not-found-P-4-4999" in excluded_slugs

    def test_a_page_with_no_claim_phrase_produces_no_candidate_at_all(self):
        page = _page("P-5", "see #4805 for background, nothing shipped here", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-P-5"

    def test_a_negated_claim_produces_no_candidate_at_all(self):
        # Task 613's negation guard, exercised through the Notion surface
        # again: a page that explicitly denies hitting a milestone must
        # not read as claiming it.
        page = _page("P-6", "we haven't hit milestone #4806 yet.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-P-6"

    def test_a_duplicate_claim_in_one_page_produces_one_candidate_not_two(self):
        page = _page(
            "P-7", "milestone #4801 shipped and milestone #4801 confirmed again.",
            _NOW - timedelta(hours=50),
        )
        milestone = _milestone(4801, state="open")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-open-milestone-P-7-4801"

    def test_confidence_boundary_exactly_24_hours_is_stale_not_fresh(self):
        page = _page("P-8", "milestone #4801 shipped.", _NOW - timedelta(hours=24))
        milestone = _milestone(4801, state="open")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert surfaced[0].confidence == 0.85

    def test_confidence_boundary_just_under_24_hours_is_fresh(self):
        page = _page("P-9", "milestone #4801 shipped.", _NOW - timedelta(hours=23, minutes=59))
        milestone = _milestone(4801, state="open")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert surfaced[0].confidence == 0.5

    def test_evidence_carries_both_the_page_and_milestone_urls(self):
        page = _page("P-10", "milestone #4801 shipped.", _NOW - timedelta(hours=50))
        milestone = _milestone(4801, state="open")

        surfaced, _excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert surfaced[0].evidence == [page.url, milestone.url]

    def test_excluded_not_found_evidence_carries_only_the_page_url(self):
        page = _page("P-11", "milestone #4999 shipped today.", _NOW - timedelta(hours=50))

        _surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert excluded[0].evidence == [page.url]

    def test_no_surfaced_or_excluded_candidates_for_an_empty_page_list(self):
        surfaced, excluded = detector.compute_gaps([], [_milestone(4801)], now=_NOW)
        assert surfaced == []
        assert excluded == []

    def test_surfaced_candidates_are_sorted_by_confidence_descending(self):
        stale = _page("P-12", "milestone #4801 shipped.", _NOW - timedelta(hours=50))
        fresh = _page("P-13", "milestone #4803 shipped.", _NOW - timedelta(hours=4))
        milestones = [_milestone(4801, state="open"), _milestone(4803, state="open")]

        surfaced, _excluded = detector.compute_gaps([fresh, stale], milestones, now=_NOW)

        assert [g.confidence for g in surfaced] == [0.85, 0.5]

    def test_a_claim_in_the_title_alone_is_extracted(self):
        page = _page("P-14", "milestone #4801 shipped.", _NOW - timedelta(hours=50), title="milestone #4801 shipped.")
        milestone = _milestone(4801, state="open")

        surfaced, _excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-open-milestone-P-14-4801"

    def test_headline_and_detail_never_grade_or_blame_the_author(self):
        # CONTRIBUTING.md's "No grading, ever" law: the text may name the
        # gap, never the page author's own error.
        page = _page("P-15", "milestone #4801 shipped.", _NOW - timedelta(hours=50))
        milestone = _milestone(4801, state="open")

        surfaced, _excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        combined = (surfaced[0].headline + surfaced[0].detail).lower()
        for word in ("mistake", "wrong", "blame", "dropped the ball", "error", "fault"):
            assert word not in combined

    def test_bare_hash_n_with_no_milestone_word_is_never_extracted_as_a_claim(self):
        page = _page("P-16", "see #4805 for background", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-P-16"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "notion-page-claims-open-milestone-NTN-O-9501-9501"
        assert result["primary_gap"]["confidence"] == 0.85

    def test_the_shipped_fixture_weighs_the_fresh_claim_in_the_tail(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "notion-page-claims-open-milestone-NTN-O-9502-9502" in tail_slugs

    def test_the_shipped_fixture_excludes_the_true_claim_and_the_not_found_and_no_claim_pages(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "claim-true-NTN-O-9503-9503" in excluded_slugs
        assert "claimed-milestone-not-found-NTN-O-9504-9599" in excluded_slugs
        assert "no-claim-phrase-NTN-O-9505" in excluded_slugs

    def test_source_is_marked_fixture_not_live(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["source"] == "fixture"

    def test_run_recipe_scan_defaults_now_to_the_real_wall_clock_when_omitted(self):
        before = datetime.now(timezone.utc)
        result = detector.run_recipe_scan()
        after = datetime.now(timezone.utc)
        generated_at = datetime.fromisoformat(result["generated_at"])
        assert before <= generated_at <= after

    def test_the_shipped_fixture_returns_the_promised_output_shape(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert set(result.keys()) == {
            "generated_at", "source", "confidence_bar", "separation_margin",
            "primary_gap", "tail", "excluded",
        }


class TestLoaders:
    """load_pages/load_milestones -- mirrors every prior recipe's own
    _load_rows guard against syntactically valid but non-list JSON."""

    def test_load_pages_parses_the_real_fixture(self):
        pages = detector.load_pages()
        assert len(pages) > 0
        assert all(isinstance(p, detector.NotionPage) for p in pages)

    def test_load_milestones_parses_the_real_fixture(self):
        milestones = detector.load_milestones()
        assert len(milestones) > 0
        assert all(isinstance(m, detector.Milestone) for m in milestones)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_pages_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_pages(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_milestones_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_milestones(bad_file)


class TestManifest:
    """The manifest itself: schema-valid, clears the oath, matches the
    fixture/detector this test file exercises."""

    def test_recipe_json_clears_validate_recipe(self):
        from seam_engine.recipes import load_recipe_manifest, validate_recipe

        manifest_path = FENCEPOST_ROOT / "RECIPES" / "notion-page-claims-open-milestone" / "recipe.json"
        manifest = load_recipe_manifest(manifest_path)
        validated = validate_recipe(manifest)
        assert validated.slug == "notion-page-claims-open-milestone"
        assert validated.toolkit == "notion+github"
        assert set(validated.scopes) == {"SearchPages", "ListMilestones"}
