"""Tests for RECIPES/notion-page-claims-dangling-milestone/detector.py's
own detection logic -- the hundred-eighteenth real recipe, and the fourth
Notion leg of the claims-* grid: a Notion page's own title+body text
invokes a real 'milestone #N' claim phrase, but no milestone with that
number exists at all. The Notion-side twin of
test_calendar_event_claims_dangling_milestone_detector.py and
test_email_claims_dangling_milestone_detector.py.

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
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "notion-page-claims-dangling-milestone" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_notion_page_claims_dangling_milestone_test", DETECTOR_PATH)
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
    def test_a_dangling_milestone_claim_is_surfaced_at_flat_confidence(self):
        page = _page("P-1", "milestone #4701 wrapped", _NOW - timedelta(hours=1))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-dangling-milestone-P-1-4701"
        assert surfaced[0].confidence == 0.8

    def test_confidence_is_not_age_gated(self):
        # Unlike notion-page-claims-unfixed-issue, this family's confidence
        # never depends on page age -- a fresh page and a stale one naming
        # the same dangling number both get the identical flat 0.8.
        fresh = _page("P-fresh", "milestone #4701 wrapped", _NOW - timedelta(minutes=1))
        stale = _page("P-stale", "milestone #4701 wrapped", _NOW - timedelta(days=90))

        surfaced_fresh, _ = detector.compute_gaps([fresh], [], now=_NOW)
        surfaced_stale, _ = detector.compute_gaps([stale], [], now=_NOW)

        assert surfaced_fresh[0].confidence == surfaced_stale[0].confidence == 0.8

    def test_a_claim_naming_a_real_open_milestone_is_excluded_not_surfaced(self):
        page = _page("P-2", "milestone #4702 shipped", _NOW - timedelta(hours=1))
        milestone = _milestone(4702, state="open")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claimed-milestone-exists-P-2-4702" in excluded_slugs

    def test_a_claim_naming_a_real_closed_milestone_is_excluded_not_surfaced(self):
        page = _page("P-3", "milestone #4703 wrapped", _NOW - timedelta(hours=1))
        milestone = _milestone(4703, state="closed")

        surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claimed-milestone-exists-P-3-4703" in excluded_slugs

    def test_a_page_with_no_claim_phrase_produces_no_candidate_at_all(self):
        page = _page("P-4", "see #4704 for background, nothing shipped", _NOW - timedelta(hours=1))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-P-4"

    def test_a_negated_claim_produces_no_candidate_at_all(self):
        # Task 613's negation guard, exercised through the Notion surface:
        # a page that explicitly denies hitting a milestone must not read
        # as claiming it.
        page = _page("P-5", "we haven't hit milestone #4705 yet.", _NOW - timedelta(hours=1))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-P-5"

    def test_a_claim_in_the_title_alone_is_extracted(self):
        page = _page("P-6", "milestone #4701 wrapped", _NOW - timedelta(hours=1), title="milestone #4701 wrapped")

        surfaced, _excluded = detector.compute_gaps([page], [], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-dangling-milestone-P-6-4701"

    def test_a_duplicate_claim_in_one_page_produces_one_candidate_not_two(self):
        page = _page("P-7", "milestone #4701 wrapped, milestone #4701 confirmed", _NOW - timedelta(hours=1))

        surfaced, _excluded = detector.compute_gaps([page], [], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].slug == "notion-page-claims-dangling-milestone-P-7-4701"

    def test_evidence_carries_only_the_page_url(self):
        page = _page("P-8", "milestone #4701 wrapped", _NOW - timedelta(hours=1))

        surfaced, _excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced[0].evidence == [page.url]

    def test_excluded_exists_evidence_carries_the_page_and_milestone_urls(self):
        page = _page("P-9", "milestone #4702 shipped", _NOW - timedelta(hours=1))
        milestone = _milestone(4702, state="open")

        _surfaced, excluded = detector.compute_gaps([page], [milestone], now=_NOW)

        assert excluded[0].evidence == [page.url, milestone.url]

    def test_no_surfaced_or_excluded_candidates_for_an_empty_page_list(self):
        surfaced, excluded = detector.compute_gaps([], [_milestone(4701)], now=_NOW)
        assert surfaced == []
        assert excluded == []

    def test_headline_and_detail_never_grade_or_blame_the_author(self):
        # CONTRIBUTING.md's "No grading, ever" law: the text may name the
        # gap, never the page author's own error.
        page = _page("P-10", "milestone #4701 wrapped", _NOW - timedelta(hours=1))

        surfaced, _excluded = detector.compute_gaps([page], [], now=_NOW)

        combined = (surfaced[0].headline + surfaced[0].detail).lower()
        for word in ("mistake", "wrong", "blame", "dropped the ball", "error", "fault"):
            assert word not in combined

    def test_bare_hash_n_with_no_milestone_word_is_never_extracted_as_a_claim(self):
        page = _page("P-11", "see #4704 for background", _NOW - timedelta(hours=1))

        surfaced, excluded = detector.compute_gaps([page], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-P-11"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "notion-page-claims-dangling-milestone-NTN-C-9201-9401"
        assert result["primary_gap"]["confidence"] == 0.8

    def test_the_shipped_fixture_excludes_the_real_milestone_and_no_claim_pages(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "claimed-milestone-exists-NTN-C-9202-9402" in excluded_slugs
        assert "no-claim-phrase-NTN-C-9203" in excluded_slugs
        assert "no-claim-phrase-NTN-C-9204" in excluded_slugs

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

        manifest_path = FENCEPOST_ROOT / "RECIPES" / "notion-page-claims-dangling-milestone" / "recipe.json"
        manifest = load_recipe_manifest(manifest_path)
        validated = validate_recipe(manifest)
        assert validated.slug == "notion-page-claims-dangling-milestone"
        assert validated.toolkit == "notion+github"
        assert set(validated.scopes) == {"SearchPages", "ListMilestones"}
