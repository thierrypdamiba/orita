"""The hundred-twenty-fourth real seam recipe: a shared Dropbox file's
own text claims a milestone shipped ("milestone #N" shipped/done/
wrapped), but the named milestone is still open.

The Dropbox-side twin of `notion-page-claims-open-milestone` and
fourteen other `*-claims-open-milestone` siblings -- the fourth and
final leg the Dropbox toolkit's own `claims-*` grid has grown this hour,
after `dropbox-file-claims-unfixed-issue` (ROADMAP.md #2911), `dropbox-
file-claims-unmerged-pr`, and `dropbox-file-claims-dangling-milestone` --
completing the row the same way `notion-page`'s own four legs completed
theirs.

Genuinely distinct from `dropbox-file-claims-dangling-milestone`: that
recipe's whole seam is a claimed milestone number that does not exist at
all; this recipe's whole seam is a claimed milestone number that DOES
exist and is still open. A single detector run only ever produces one
shape of gap for a given claim, so the two recipes never compete over
the same claim.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim.

Asks the oath for no new scope: `SearchFileContent` and `ListMilestones`
both already sit cleared. Fixture-only, MOCK ONLY, same WIP shape every
other non-GitHub/X toolkit in this engine already carries.

Confidence is age-gated by the file's own `last_modified_at`, holding
`calendar-event-claims-open-milestone`'s and `notion-page-claims-open-
milestone`'s identical 0.85/0.5 bar exactly -- NOT `dropbox-file-claims-
unfixed-issue`'s own 0.85/0.55 bar: a claim checked within 24 hours of
the file's own last edit might still be a race (the milestone actually
closing out moments after the file was last touched) rather than a
settled overclaim -- unlike `dropbox-file-claims-dangling-milestone`'s
flat 0.8, an open milestone really could close at any moment, so the
grace period means something here.

This never grades or blames whoever wrote the file -- CONTRIBUTING.md's
"No grading, ever" law, same as every recipe in this engine.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from seam_engine.milestone_claims import claimed_milestone_numbers as _claimed_milestone_numbers
from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "dropbox_file_claims_open_milestone"
DEFAULT_FILES_FIXTURE = _FIXTURE_DIR / "files.json"
DEFAULT_MILESTONES_FIXTURE = _FIXTURE_DIR / "milestones.json"

# A claim checked within this window of the file's own last edit may
# just be a race rather than a genuine, settled overclaim -- the
# identical bar every claims-open-milestone sibling already holds itself
# to.
_STALE_HOURS = 24.0


def _load_rows(path: Path) -> list[Any]:
    """Refuses a syntactically valid but non-list payload with a named
    error, the same guard every sibling detector's own `_load_rows`
    holds."""
    rows = json.loads(Path(path).read_text())
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a JSON list, got {type(rows).__name__}")
    return rows


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class DropboxFile:
    path: str
    owner: str
    text: str
    last_modified_at: datetime
    url: str


@dataclass
class Milestone:
    number: int
    title: str
    state: str
    url: str


def load_files(path: Path | None = None) -> list[DropboxFile]:
    rows = _load_rows(path or DEFAULT_FILES_FIXTURE)
    return [
        DropboxFile(
            path=r["path"], owner=r["owner"], text=r["text"],
            last_modified_at=_parse_ts(r["last_modified_at"]), url=r["url"],
        )
        for r in rows
    ]


def load_milestones(path: Path | None = None) -> list[Milestone]:
    rows = _load_rows(path or DEFAULT_MILESTONES_FIXTURE)
    return [
        Milestone(number=r["number"], title=r["title"], state=r["state"], url=r["url"])
        for r in rows
    ]


def _find_milestone(number: int, milestones: list[Milestone]) -> Milestone | None:
    for milestone in milestones:
        if milestone.number == number:
            return milestone
    return None


def compute_gaps(
    files: list[DropboxFile], milestones: list[Milestone], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every other recipe's
    own `compute_gaps`."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for file in sorted(files, key=lambda f: f.path):
        numbers = _claimed_milestone_numbers(file.text)
        if not numbers:
            excluded.append(GapCandidate(
                slug=f"no-claim-phrase-{file.path}",
                headline=f"Dropbox file {file.path} names no milestone claim",
                detail=(
                    f"'{file.path}' ({file.url}) carries no 'milestone #N' claim phrase "
                    "(or only a negated one). No seam here."
                ),
                confidence=0.0,
                evidence=[file.url],
            ))
            continue

        for number in dict.fromkeys(numbers):
            milestone = _find_milestone(number, milestones)
            if milestone is None:
                excluded.append(GapCandidate(
                    slug=f"claimed-milestone-not-found-{file.path}-{number}",
                    headline=f"Dropbox file {file.path} claims milestone #{number}, which doesn't exist",
                    detail=(
                        f"'{file.path}' ({file.url}) claims milestone #{number} shipped, but "
                        "no such milestone exists. No seam here (see "
                        "dropbox-file-claims-dangling-milestone)."
                    ),
                    confidence=0.0,
                    evidence=[file.url],
                ))
                continue

            if milestone.state == "closed":
                excluded.append(GapCandidate(
                    slug=f"claim-true-{file.path}-{number}",
                    headline=f"Dropbox file {file.path}'s claim about milestone #{number} holds",
                    detail=(
                        f"'{file.path}' ({file.url}) claims milestone #{number} "
                        f"('{milestone.title}') shipped; the milestone is closed. No seam here."
                    ),
                    confidence=0.0,
                    evidence=[file.url, milestone.url],
                ))
                continue

            age_hours = (now - file.last_modified_at).total_seconds() / 3600.0
            confidence = 0.85 if age_hours >= _STALE_HOURS else 0.5
            surfaced.append(GapCandidate(
                slug=f"dropbox-file-claims-open-milestone-{file.path}-{number}",
                headline=f"Dropbox file {file.path} claims milestone #{number} shipped, but it's still open",
                detail=(
                    f"'{file.path}' ({file.url}, last modified {file.last_modified_at.isoformat()}, "
                    f"{age_hours:.1f}h ago) claims milestone #{number} ('{milestone.title}') "
                    f"shipped; the milestone's real state is '{milestone.state}'."
                ),
                confidence=confidence,
                evidence=[file.url, milestone.url],
            ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    files_path: Path | None = None,
    milestones_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    files = load_files(files_path)
    milestones = load_milestones(milestones_path)
    surfaced, excluded = compute_gaps(files, milestones, now=now)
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
