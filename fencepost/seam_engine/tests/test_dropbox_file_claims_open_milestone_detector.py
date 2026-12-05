"""Tests for RECIPES/dropbox-file-claims-open-milestone/detector.py's own
detection logic -- the hundred-twenty-fourth real recipe, and the fourth
and final leg the Dropbox toolkit's own claims-* grid has grown this
hour.

Loaded the same way `seam_engine.recipes.load_detector` loads any recipe's
detector at runtime, so this test exercises the exact module a live scan
would import, not a copy.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "dropbox-file-claims-open-milestone" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_dropbox_file_claims_open_milestone_test", DETECTOR_PATH)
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


def _milestone(number: int, state: str = "open") -> "detector.Milestone":
    return detector.Milestone(
        number=number, title=f"Milestone {number}", state=state,
        url=f"https://github.com/example/example-repo/milestone/{number}",
    )


class TestComputeGaps:
    def test_a_stale_open_milestone_claim_is_surfaced_at_high_confidence(self):
        file = _file("/f1.md", "Milestone #7 shipped last week.", _NOW - timedelta(hours=50))
        milestone = _milestone(7, state="open")

        surfaced, excluded = detector.compute_gaps([file], [milestone], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "dropbox-file-claims-open-milestone-/f1.md-7"
        assert surfaced[0].confidence == 0.85

    def test_a_fresh_open_milestone_claim_is_surfaced_at_low_confidence(self):
        file = _file("/f2.md", "Milestone #7 wrapped this morning.", _NOW - timedelta(hours=2))
        milestone = _milestone(7, state="open")

        surfaced, excluded = detector.compute_gaps([file], [milestone], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.5

    def test_a_closed_claimed_milestone_is_excluded_not_surfaced(self):
        file = _file("/f3.md", "Milestone #8 done, shipped last week.", _NOW - timedelta(hours=50))
        milestone = _milestone(8, state="closed")

        surfaced, excluded = detector.compute_gaps([file], [milestone], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claim-true-/f3.md-8" in excluded_slugs

    def test_a_claim_naming_a_nonexistent_milestone_is_excluded_not_surfaced(self):
        file = _file("/f4.md", "Milestone #99 done today.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([file], [], now=_NOW)

        assert surfaced == []
        excluded_slugs = {g.slug for g in excluded}
        assert "claimed-milestone-not-found-/f4.md-99" in excluded_slugs

    def test_a_file_with_no_claim_phrase_produces_no_candidate_at_all(self):
        file = _file("/f5.md", "Nothing milestone-shaped to claim here.", _NOW - timedelta(hours=50))

        surfaced, excluded = detector.compute_gaps([file], [], now=_NOW)

        assert surfaced == []
        assert excluded[0].slug == "no-claim-phrase-/f5.md"


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "dropbox-file-claims-open-milestone-/Fencepost Launch/status-doc-3.md-7"
        assert result["primary_gap"]["confidence"] == 0.85

    def test_the_shipped_fixture_weighs_the_fresh_claim_in_the_tail(self):
        result = detector.run_recipe_scan(now=_NOW)
        tail_slugs = {g["slug"] for g in result["tail"]}
        assert "dropbox-file-claims-open-milestone-/Fencepost Launch/sprint-notes-week-11.md-7" in tail_slugs

    def test_the_shipped_fixture_excludes_the_closed_and_the_dangling_and_no_claim_files(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "claim-true-/Fencepost Launch/known-issues-3.md-8" in excluded_slugs
        assert "claimed-milestone-not-found-/Fencepost Launch/changelog-draft-3.md-99" in excluded_slugs
        assert "no-claim-phrase-/Fencepost Launch/onboarding-checklist-4.md" in excluded_slugs

    def test_the_shipped_fixture_returns_the_promised_output_shape(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert set(result.keys()) == {
            "generated_at", "source", "confidence_bar", "separation_margin",
            "primary_gap", "tail", "excluded",
        }
        assert result["source"] == "fixture"


class TestLoaders:
    def test_load_files_parses_the_real_fixture(self):
        files = detector.load_files()
        assert len(files) > 0
        assert all(isinstance(f, detector.DropboxFile) for f in files)

    def test_load_milestones_parses_the_real_fixture(self):
        milestones = detector.load_milestones()
        assert len(milestones) > 0
        assert all(isinstance(m, detector.Milestone) for m in milestones)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_files_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_files(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_milestones_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_milestones(bad_file)
