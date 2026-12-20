"""Tests for RECIPES/tag-ahead-of-manifest-version/detector.py's own
detection logic (ROADMAP.md #3169) -- the hundred-twenty-seventh real
recipe: a git tag already shipped a newer release, but the project's own
version manifest still names the old one.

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
DETECTOR_PATH = FENCEPOST_ROOT / "RECIPES" / "tag-ahead-of-manifest-version" / "detector.py"

_spec = importlib.util.spec_from_file_location("seam_engine._recipe_tag_ahead_of_manifest_version_test", DETECTOR_PATH)
detector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = detector
_spec.loader.exec_module(detector)

_NOW = datetime(2026, 12, 20, 14, 0, 0, tzinfo=timezone.utc)


def _manifest(path: str, version: str) -> "detector.ManifestVersion":
    return detector.ManifestVersion(
        path=path, version=version,
        url=f"https://github.com/example/example-repo/blob/main/{path}",
    )


def _tag(name: str, sha: str = "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4",
         pushed_at: datetime = _NOW) -> "detector.Tag":
    return detector.Tag(
        name=name, sha=sha, pushed_at=pushed_at,
        url=f"https://github.com/example/example-repo/releases/tag/{name}",
    )


class TestParseSemver:
    def test_parses_a_bare_triple(self):
        assert detector._parse_semver("1.4.0") == (1, 4, 0)

    def test_strips_a_leading_v(self):
        assert detector._parse_semver("v1.4.0") == (1, 4, 0)

    def test_rejects_a_prerelease_suffixed_string(self):
        assert detector._parse_semver("1.4.0-rc.1") is None

    def test_rejects_a_non_numeric_component(self):
        assert detector._parse_semver("1.4.x") is None

    def test_rejects_a_two_part_version(self):
        assert detector._parse_semver("1.4") is None


class TestLatestReleaseTag:
    def test_picks_the_highest_semver_among_several(self):
        tags = [_tag("v1.3.0"), _tag("v1.4.0"), _tag("v1.2.9")]
        best, tup = detector._latest_release_tag(tags)
        assert best.name == "v1.4.0"
        assert tup == (1, 4, 0)

    def test_skips_prerelease_tags_entirely(self):
        tags = [_tag("v1.4.0"), _tag("v1.5.0-rc.1")]
        best, tup = detector._latest_release_tag(tags)
        assert best.name == "v1.4.0"

    def test_skips_unparseable_tag_names(self):
        tags = [_tag("v1.4.0"), _tag("latest")]
        best, tup = detector._latest_release_tag(tags)
        assert best.name == "v1.4.0"

    def test_returns_none_when_nothing_parses(self):
        assert detector._latest_release_tag([_tag("latest"), _tag("v1.5.0-rc.1")]) is None

    def test_returns_none_on_an_empty_list(self):
        assert detector._latest_release_tag([]) is None


class TestComputeGaps:
    def test_a_manifest_behind_the_latest_tag_is_surfaced_at_the_bar_past_24h(self):
        m = _manifest("pyproject.toml", "1.3.0")
        tag = _tag("v1.4.0", pushed_at=_NOW - timedelta(days=5))

        surfaced, excluded = detector.compute_gaps([m], [tag], now=_NOW)

        assert excluded == []
        assert len(surfaced) == 1
        assert surfaced[0].slug == "tag-ahead-of-manifest-version-pyproject.toml-1.3.0-v1.4.0"
        assert surfaced[0].confidence == 0.70

    def test_a_manifest_behind_a_tag_pushed_under_24h_ago_scores_below_the_bar(self):
        m = _manifest("pyproject.toml", "1.3.0")
        tag = _tag("v1.4.0", pushed_at=_NOW - timedelta(hours=3))

        surfaced, excluded = detector.compute_gaps([m], [tag], now=_NOW)

        assert len(surfaced) == 1
        assert surfaced[0].confidence == 0.45

    def test_a_manifest_already_matching_the_latest_tag_is_excluded(self):
        m = _manifest("Cargo.toml", "1.4.0")
        tag = _tag("v1.4.0", pushed_at=_NOW - timedelta(days=5))

        surfaced, excluded = detector.compute_gaps([m], [tag], now=_NOW)

        assert surfaced == []
        assert len(excluded) == 1
        assert excluded[0].slug == "tag-ahead-already-caught-up-Cargo.toml-1.4.0"
        assert excluded[0].confidence == 0.0

    def test_a_manifest_ahead_of_the_latest_tag_is_excluded_too(self):
        m = _manifest("Cargo.toml", "2.0.0")
        tag = _tag("v1.4.0", pushed_at=_NOW - timedelta(days=5))

        surfaced, excluded = detector.compute_gaps([m], [tag], now=_NOW)

        assert surfaced == []
        assert len(excluded) == 1
        assert excluded[0].slug == "tag-ahead-already-caught-up-Cargo.toml-2.0.0"

    @pytest.mark.parametrize("version", [
        "2.0.0-rc.1", "2.0.0-alpha", "2.0.0-beta.2", "2.0.0-dev",
        "2.0.0-SNAPSHOT", "2.0.0+build.5", "2.0.0-nightly",
    ])
    def test_a_prerelease_or_build_suffixed_manifest_version_is_excluded_outright(self, version: str):
        m = _manifest("package.json", version)
        tag = _tag("v1.4.0", pushed_at=_NOW - timedelta(days=5))

        surfaced, excluded = detector.compute_gaps([m], [tag], now=_NOW)

        assert surfaced == []
        assert len(excluded) == 1
        assert excluded[0].confidence == 0.0
        assert "pre-release" in excluded[0].headline

    def test_an_unparseable_manifest_version_is_excluded_not_crashed_on(self):
        m = _manifest("VERSION", "latest")

        surfaced, excluded = detector.compute_gaps([m], [_tag("v1.4.0")], now=_NOW)

        assert surfaced == []
        assert len(excluded) == 1
        assert excluded[0].slug == "tag-ahead-unparseable-manifest-VERSION-latest"

    def test_no_release_shaped_tag_at_all_is_excluded_not_crashed_on(self):
        m = _manifest("pyproject.toml", "1.3.0")

        surfaced, excluded = detector.compute_gaps([m], [_tag("v1.5.0-rc.1")], now=_NOW)

        assert surfaced == []
        assert len(excluded) == 1
        assert excluded[0].slug == "tag-ahead-no-release-tag-pyproject.toml-1.3.0"

    def test_multiple_manifests_are_each_evaluated_independently(self):
        behind = _manifest("pyproject.toml", "1.3.0")
        caught_up = _manifest("Cargo.toml", "1.4.0")
        prerelease = _manifest("package.json", "2.0.0-rc.1")
        tag = _tag("v1.4.0", pushed_at=_NOW - timedelta(days=5))

        surfaced, excluded = detector.compute_gaps(
            [behind, caught_up, prerelease], [tag], now=_NOW
        )

        assert {g.slug for g in surfaced} == {
            "tag-ahead-of-manifest-version-pyproject.toml-1.3.0-v1.4.0"
        }
        assert {g.slug for g in excluded} == {
            "tag-ahead-already-caught-up-Cargo.toml-1.4.0",
            "tag-ahead-prerelease-manifest-package.json-2.0.0-rc.1",
        }


class TestRunRecipeScan:
    def test_the_shipped_fixture_elects_exactly_one_primary_gap(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert result["primary_gap"] is not None
        assert result["primary_gap"]["slug"] == "tag-ahead-of-manifest-version-pyproject.toml-1.3.0-v1.4.0"
        assert result["primary_gap"]["confidence"] == 0.70

    def test_the_shipped_fixture_excludes_the_prerelease_and_the_caught_up_manifest(self):
        result = detector.run_recipe_scan(now=_NOW)
        excluded_slugs = {g["slug"] for g in result["excluded"]}
        assert "tag-ahead-prerelease-manifest-package.json-2.0.0-rc.1" in excluded_slugs
        assert "tag-ahead-already-caught-up-Cargo.toml-1.4.0" in excluded_slugs

    def test_output_shape_matches_every_other_recipes_run_recipe_scan(self):
        result = detector.run_recipe_scan(now=_NOW)
        assert set(result.keys()) == {
            "generated_at", "source", "confidence_bar", "separation_margin",
            "primary_gap", "tail", "excluded",
        }
        assert result["source"] == "fixture"


class TestLoaders:
    """load_manifest_versions/load_tags -- mirrors every prior recipe's own
    _load_rows guard against syntactically valid but non-list JSON."""

    def test_load_manifest_versions_parses_the_real_fixture(self):
        manifests = detector.load_manifest_versions()
        assert len(manifests) > 0
        assert all(isinstance(m, detector.ManifestVersion) for m in manifests)

    def test_load_tags_parses_the_real_fixture(self):
        tags = detector.load_tags()
        assert len(tags) > 0
        assert all(isinstance(t, detector.Tag) for t in tags)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_manifest_versions_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_manifest_versions(bad_file)

    @pytest.mark.parametrize("bad_value", [{"a": 1}, 5, None, "x", True])
    def test_load_tags_raises_named_error_not_typeerror_when_json_is_not_a_list(
        self, tmp_path: Path, bad_value: object
    ):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text(json.dumps(bad_value))
        with pytest.raises(ValueError, match="expected a JSON list"):
            detector.load_tags(bad_file)
