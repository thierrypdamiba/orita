"""Hundred-twenty-seventh real seam recipe (ROADMAP.md #3169): a git tag
already shipped a newer release, but the project's own version manifest
(`pyproject.toml`, `package.json`, `Cargo.toml`, or any sibling file
carrying a `version` field) still names the OLD one.

Read-only in spirit, MOCK ONLY in practice, same as every recipe before
this one: this module only ever reads two local fixture files
(`manifest_versions.json`, `tags.json`), shaped like what `GetFileContents`
and `ListTags` would actually return. Neither scope is new -- both already
sit on `SCOPES.md`'s cleared oath table under the `github` row, and both
are already exercised by `../manifest-version-never-tagged/`.

Distinct from that closest sibling, which watches the same two sources in
the OPPOSITE direction: it starts from a version string in the manifest and
asks whether any tag was ever pushed for it at all (manifest ahead of git,
or simply untagged). This recipe starts from the tag side instead and asks
whether the manifest ever caught back UP: a release already went out --
`git tag` was run, the number is public, a human or a release bot already
called it done -- and the file that is supposed to say what the project is
currently on still names the version before it. Every clone built from
`main` after that tag, and every tool that reads the manifest instead of
the tag list (a `--version` flag, a Dockerfile `ARG`, a badge), quietly
reports being one release behind reality, and nothing in the API or the UI
ever flags it -- the manifest and the tag list are two independent files,
and only holding both at once, in order, shows the gap between them.

Ordering, not exact-match: unlike every sibling recipe's `_find_tag`-style
check, this one has to ask "which came first" -- a bare `(major, minor,
patch)` integer comparison, not a fuzzy one. A tag or a manifest version
that doesn't parse as a clean, non-prerelease `X.Y.Z` is skipped out of the
comparison pool entirely, structurally, before any judgment is made --
not scored, not excluded-as-a-candidate, because no claim about a gap is
being made about it at all. A pre-release/build-metadata-suffixed MANIFEST
version (`2.0.0-rc.1`) is excluded outright, named not hidden: the author
already said, in the string itself, "not released yet," so there is no
claim of being caught up for a real tag to outrun.

Age-gated the same way `../tag-never-released/` gates its own "a tag
exists, nothing claims it" seam: a tag pushed within the last 24 hours
still surfaces (named, not hidden) but scores below `ranking.CONFIDENCE_BAR`
-- a human may be mid-bump, about to commit the manifest update within the
day. At or past 24 hours the signal is unambiguous and scores at the bar.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from seam_engine.scan import GapCandidate
from seam_engine.version_claims import PRERELEASE_MARKER_RE as _PRERELEASE_MARKER_RE

_HERE = Path(__file__).resolve().parent
DEFAULT_MANIFESTS_FIXTURE = _HERE.parents[1] / "fixtures" / "tag_ahead_of_manifest_version" / "manifest_versions.json"
DEFAULT_TAGS_FIXTURE = _HERE.parents[1] / "fixtures" / "tag_ahead_of_manifest_version" / "tags.json"

# Same vocabulary, same regex, as `../manifest-version-never-tagged/detector.py`'s
# own check -- semver's own way of a human saying "not released yet,"
# checked identically on both a manifest version and a tag name. Imported
# from `seam_engine.version_claims` rather than redefined locally --
# `tools/duplicate_regex_check.py` refuses two local copies of the same
# pattern on sight (task 397's own standing campaign), so this sibling
# pair shares one real definition instead of two mirrors of it.

_SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")

# Mirrors `../tag-never-released/detector.py`'s own 24h bar for the identical
# reason: a freshly-pushed tag deserves a short, ordinary window before its
# own manifest catching up is treated as a real gap rather than routine lag.
_YOUNG_TAG_WINDOW = timedelta(hours=24)


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _normalize_version(v: str) -> str:
    """Strip a single optional leading `v`/`V` -- identical to the sibling
    recipe's own `_normalize_version`, the same ordinary spelling
    convention on both a tag name and a manifest field."""
    return v[1:] if v and v[0] in ("v", "V") else v


def _parse_semver(v: str) -> tuple[int, int, int] | None:
    """A bare, non-prerelease `X.Y.Z` as an orderable integer tuple, or
    `None` if the string isn't shaped that way (a prerelease suffix, a
    missing component, a non-numeric component) -- deliberately narrow:
    this recipe only ever compares two things it can order with total
    confidence, never a guess at how a fuzzier scheme sorts."""
    m = _SEMVER_RE.match(_normalize_version(v))
    if m is None:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


@dataclass
class ManifestVersion:
    path: str
    version: str
    url: str


@dataclass
class Tag:
    name: str
    sha: str
    pushed_at: datetime
    url: str


def _load_rows(path: Path) -> list[Any]:
    rows = json.loads(Path(path).read_text())
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a JSON list, got {type(rows).__name__}")
    return rows


def load_manifest_versions(path: Path | None = None) -> list[ManifestVersion]:
    rows = _load_rows(path or DEFAULT_MANIFESTS_FIXTURE)
    return [ManifestVersion(path=r["path"], version=r["version"], url=r["url"]) for r in rows]


def load_tags(path: Path | None = None) -> list[Tag]:
    rows = _load_rows(path or DEFAULT_TAGS_FIXTURE)
    return [
        Tag(name=r["name"], sha=r["sha"], pushed_at=_parse_ts(r["pushed_at"]), url=r["url"])
        for r in rows
    ]


def _latest_release_tag(tags: list[Tag]) -> tuple[Tag, tuple[int, int, int]] | None:
    """The highest-semver tag among those that are both prerelease-free and
    parseable as a bare `X.Y.Z` -- a prerelease-suffixed tag is not a real
    release and never enters this comparison, and a tag whose name doesn't
    parse at all is skipped the same structural way, before any gap
    judgment is made. `None` if no such tag exists at all."""
    best: Tag | None = None
    best_tuple: tuple[int, int, int] | None = None
    for t in tags:
        if _PRERELEASE_MARKER_RE.search(t.name):
            continue
        parsed = _parse_semver(t.name)
        if parsed is None:
            continue
        if best_tuple is None or parsed > best_tuple:
            best, best_tuple = t, parsed
    if best is None or best_tuple is None:
        return None
    return best, best_tuple


def compute_gaps(
    manifests: list[ManifestVersion], tags: list[Tag], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every prior recipe's
    `compute_gaps`."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    latest = _latest_release_tag(tags)

    for m in manifests:
        if _PRERELEASE_MARKER_RE.search(m.version):
            excluded.append(GapCandidate(
                slug=f"tag-ahead-prerelease-manifest-{m.path}-{m.version}",
                headline=f"'{m.path}' declares {m.version}, marked pre-release -- not a gap",
                detail=(
                    f"{m.path} carries version {m.version!r}, which names its own "
                    "pre-release/build-metadata suffix. The author already said, in "
                    "the version string itself, that this one is not released yet, "
                    "so there is no claim of being caught up for a real tag to outrun."
                ),
                confidence=0.0,
                evidence=[m.url],
            ))
            continue

        m_tuple = _parse_semver(m.version)
        if m_tuple is None:
            excluded.append(GapCandidate(
                slug=f"tag-ahead-unparseable-manifest-{m.path}-{m.version}",
                headline=f"'{m.path}' declares {m.version}, not a bare X.Y.Z -- nothing to order it against",
                detail=(
                    f"{m.path} carries version {m.version!r}, which this recipe's "
                    "narrow, non-fuzzy ordering cannot parse as a plain "
                    "major.minor.patch triple. No ordering claim is made either way."
                ),
                confidence=0.0,
                evidence=[m.url],
            ))
            continue

        if latest is None:
            excluded.append(GapCandidate(
                slug=f"tag-ahead-no-release-tag-{m.path}-{m.version}",
                headline=f"no release-shaped tag exists yet to compare '{m.path}' against",
                detail=(
                    "No pushed tag in the record parses as a bare, non-prerelease "
                    "X.Y.Z, so there is nothing a manifest version could be behind."
                ),
                confidence=0.0,
                evidence=[m.url],
            ))
            continue

        tag, tag_tuple = latest
        if tag_tuple <= m_tuple:
            excluded.append(GapCandidate(
                slug=f"tag-ahead-already-caught-up-{m.path}-{m.version}",
                headline=f"'{m.path}' already names {m.version}, at or ahead of the latest tagged release {tag.name}",
                detail=(
                    f"{m.path} declares {m.version!r}; the highest release-shaped tag "
                    f"on record is {tag.name!r}. The manifest is not behind. No seam here."
                ),
                confidence=0.0,
                evidence=[m.url, tag.url],
            ))
            continue

        age = now - tag.pushed_at
        if age < _YOUNG_TAG_WINDOW:
            confidence = 0.45
        else:
            confidence = 0.70

        surfaced.append(GapCandidate(
            slug=f"tag-ahead-of-manifest-version-{m.path}-{m.version}-{tag.name}",
            headline=f"tag {tag.name} shipped, but '{m.path}' still names {m.version}",
            detail=(
                f"Tag {tag.name!r} was pushed {age.days} day(s) ago, naming a release "
                f"newer than the {m.version!r} still declared in {m.path}. Pushing a "
                "tag and bumping the manifest that is supposed to track it are "
                "independent actions -- nothing in the API or the UI ever flags a "
                "manifest that never caught up."
            ),
            confidence=confidence,
            evidence=[tag.url, m.url],
        ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    manifests_path: Path | None = None,
    tags_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every prior
    recipe's `run_recipe_scan` -- `source: "fixture"` is the honest WIP
    marker this recipe carries until the Hand's gateway carries a live
    `GetFileContents`/`ListTags` read and these two loaders are swapped
    for real reads. The detection logic does not change when that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    manifests = load_manifest_versions(manifests_path)
    tags = load_tags(tags_path)
    surfaced, excluded = compute_gaps(manifests, tags, now=now)
    ranking = rank(surfaced)
    primary = ranking.primary

    return {
        "generated_at": now.isoformat(),
        "source": "fixture",
        "confidence_bar": ranking.confidence_bar,
        "separation_margin": ranking.separation_margin,
        "primary_gap": asdict(primary) if primary else None,
        "tail": [asdict(g) for g in ranking.tail],
        "excluded": [asdict(g) for g in excluded],
    }


if __name__ == "__main__":
    import sys
    print(json.dumps(run_recipe_scan(), indent=2, default=str))
    sys.exit(0)
