"""Tests for RECIPES/dropbox-file-claims-unfixed-issue/detector.py's own
detection logic -- the hundred-twenty-first real recipe, and the first
Dropbox leg of the claims-unfixed-issue family: a shared Dropbox file
invokes a real closing keyword against an issue, but the issue never
actually closed.

Loaded the same way `seam_engine.recipes.load_detector` loads any recipe's
detector at runtime (`importlib.util.spec_from_file_location`), so this test
exercises the exact module a live scan would import, not a copy -- same
discipline as `test_notion_page_claims_unfixed_issue_detector.py`.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "dropbox-file-claims-unfixed-issue" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_dropbox_file_claims_unfixed_issue_test", DETECTOR_PATH)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 12, 5, 16, 0, 0, tzinfo=timezone.utc)


def _file(path: str, text: str, last_modified_at: datetime, *, owner: str = "some-teammate") -> "detector.DropboxFile":
    return detector.DropboxFile(
        path=path, owner=owner, text=text,
        last_modified_at=last_modified_at,
        url=f"https://www.dropbox.com/scl/fi/example{path}",
    )


def _issue(number: int, state: str = "open") -> "detector.Issue":
    return detector.Issue(
        number=number, title=f"Issue {number}", state=state,
        url=f"https://github.com/example/example-repo/issues/{number}",
    )


class TestClaimedIssueNumbers:
    def test_fixes_hash_n(self):
        assert detector._claimed_issue_numbers("Fixes #2201.") == [2201]

    def test_closes_hash_n(self):
        assert detector._claimed_issue_numbers("Closes #2202 this time.") == [2202]

    def test_resolves_hash_n(self):
        assert detector._claimed_issue_numbers("Resolves #2203.") == [2203]

    def test_past_tense_fixed_hash_n(self):
        assert detector._claimed_issue_numbers("Fixed #2204.") == [2204]

    def test_case_insensitive(self):
        assert detector._claimed_issue_numbers("FIXES #2205.") == [2205]

    def test_present_participle_closing_never_matches(self):
        # Iron Rule #8's own prescribed safe form must never trip this
        # recipe's claim grammar either.
        assert detector._claimed_issue_numbers("Closing #2206 today, in prose only.") == []

    def test_bare_hash_n_with_no_claim_verb_is_never_extracted(self):
        assert detector._claimed_issue_numbers("See #2207 for background.") == []

    def test_multiple_claims_in_one_file(self):
        assert detector._claimed_issue_numbers("Fixes #2201. Closes #2202.") == [2201, 2202]

    def test_duplicate_claim_in_one_file_is_not_deduplicated_at_extraction(self):
        # De-duplication happens in compute_gaps, not here -- this function
        # is a pure extraction, faithfully reporting every match.
        assert detector._claimed_issue_numbers("Fixes #2201 and closes #2201 again.") == [2201, 2201]


class TestConfidenceFor:
    def test_a_file_touched_recently_scores_the_lower_bar(self):
        modified = _NOW - timedelta(hours=2)
        assert detector._confidence_for(modified, now=_NOW) == 0.55

    def test_a_file_untouched_for_a_full_day_scores_the_higher_bar(self):
        modified = _NOW - timedelta(hours=72)
        assert detector._confidence_for(modified, now=_NOW) == 0.85

    def test_exactly_the_grace_window_boundary_scores_the_higher_bar(self):
        modified = _NOW - timedelta(hours=24)
        assert detector._confidence_for(modified, now=_NOW) == 0.85

    def test_just_under_the_grace_window_scores_the_lower_bar(self):
        modified = _NOW - timedelta(hours=24) + timedelta(seconds=1)
        assert detector._confidence_for(modified, now=_NOW) == 0.55

    def test_grace_window_constant_is_twenty_four_hours(self):
        assert detector._EDIT_GRACE_WINDOW_HOURS == 24.0


class TestComputeGaps:
    def test_a_stale_unfixed_claim_is_surfaced_at_high_confidence(self):
        file = _file("/f1.md", "Fixes #2201.", _NOW - timedelta(hours=50))
        issue = _issue(2201, state="open")

        surfaced, excluded = detector.compute_gaps([file], [issue], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "dropbox-file-claims-unfixed-issue-/f1.md-2201"
        assert surfaced[0].confidence == 0.85

    def test_a_fresh_unfixed_claim_is_surfaced_at_low_confidence(self):
        file = _file("/f2.md", "Resolves #2203.", _NOW - timedelta(hours=4))
        issue = _issue(2203, state="open")

        surfaced, excluded = detector.compute_gaps([file], [issue], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.55

    def test_a_closed_claimed_issue_is_excluded_not_surfaced(self):
        file = _file("/f3.md", "Closes #2202.", _NOW - timedelta(hours=50))
        issue = _issue(2202, state="closed")

        surfaced, excluded = detector.compute_gaps([file], [issue], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claim-true-/f3.md-2202" in excluded_slugs

    def test_a_claim_naming_an_issue_that_does_not_exist_is_excluded_not_surfaced(self):
        file = _file("/f4.md", "Fix #2999 today.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([file], [], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claimed-issue-not-found-/f4.md-2999" in excluded_slugs

    def test_a_file_with_no_claim_phrase_produces_no_candidate_at_all(self):
        file = _file("/f5.md", "Housekeeping only, see #2205 for background.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([file], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-/f5.md"

    def test_a_duplicate_claim_in_one_file_produces_one_candidate_not_two(self):
        file = _file("/f6.md", "Fixes #2201 and closes #2201 again.", _NOW - timedelta(hours=50))
        issue = _issue(2201, state="open")

        surfaced, excluded = detector.compute_gaps([file], [issue], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].slug == "dropbox-file-claims-unfixed-issue-/f6.md-2201"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "dropbox-file-claims-unfixed-issue-/Fencepost Launch/status-doc.md-2201"
        assert result["primary_gap"]["confidence"] == 0.85

    def test_the_shipped_fixture_weighs_the_fresh_claim_in_the_tail(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "dropbox-file-claims-unfixed-issue-/Fencepost Launch/sprint-notes-week-9.md-2203" in tail_slugs

    def test_the_shipped_fixture_excludes_the_true_claim_and_the_dangling_and_no_claim_files(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "claim-true-/Fencepost Launch/known-issues.md-2202" in excluded_slugs
        assert "claimed-issue-not-found-/Fencepost Launch/changelog-draft.md-2999" in excluded_slugs
        assert "no-claim-phrase-/Fencepost Launch/onboarding-checklist.md" in excluded_slugs

    def test_the_shipped_fixture_returns_the_promised_output_shape(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert set(result.keys()) == {
            "generated_at", "source", "confidence_bar", "separation_margin",
            "primary_gap", "tail", "excluded",
        }
        assert result["source"] == "fixture"


class TestLoaders:
    """load_files/load_issues -- mirrors every prior recipe's own
    _load_rows guard against syntactically valid but non-list JSON."""

    def test_load_files_parses_the_real_fixture(self):
        files = detector.load_files()
        assert len(files) > 0
        assert all(isinstance(f, detector.DropboxFile) for f in files)

    def test_load_issues_parses_the_real_fixture(self):
        issues = detector.load_issues()
        assert len(issues) > 0
        assert all(isinstance(i, detector.Issue) for i in issues)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_files_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_files(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_issues_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_issues(bad_file)
