"""The hundred-twenty-third real seam recipe: a shared Dropbox file's own
text invokes a real "milestone #N" claim phrase, but no milestone with
that number exists at all.

The Dropbox-side twin of `notion-page-claims-dangling-milestone` and
every other `*-claims-dangling-milestone` sibling -- the sixteenth leg of
that family, and the third leg the Dropbox toolkit's own `claims-*` grid
has grown (after `dropbox-file-claims-unfixed-issue`, ROADMAP.md #2911,
and `dropbox-file-claims-unmerged-pr`).

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim
-- the same shared "milestone #N" grammar every `*-claims-*-milestone`
sibling already imports, rather than a copy retyped a second time for
the Dropbox toolkit specifically.

Asks the oath for no new scope: `SearchFileContent` sits cleared since
`dropbox-file-claims-unfixed-issue`; `ListMilestones` already sits
cleared under the `github` row. Fixture-only, MOCK ONLY, same WIP shape
every other non-GitHub/X toolkit in this engine already carries.

The seam: a "milestone #N" claim phrase inside a Dropbox file's own text
names a milestone number that does not exist at all. If the number DOES
resolve to a real milestone -- open or closed, this recipe does not care
which -- the claim is excluded here, named not hidden: whether that
claim is TRUE is `dropbox-file-claims-open-milestone`'s own seam, not
this one's. This never grades or blames whoever wrote the file --
CONTRIBUTING.md's "No grading, ever" law, same as every recipe in this
engine.

Confidence is flat (0.8), not age-gated -- mirrors every other
`*-claims-dangling-milestone` sibling's own reasoning: an OPEN milestone
could close at any moment, so a fresh claim about an open one might just
be a race the file hasn't caught up to yet -- but a milestone number
that does not exist right now will not spontaneously start existing
later no matter how long the file sits un-re-edited, so there is no
grace period that means anything here.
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
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "dropbox_file_claims_dangling_milestone"
DEFAULT_FILES_FIXTURE = _FIXTURE_DIR / "files.json"
DEFAULT_MILESTONES_FIXTURE = _FIXTURE_DIR / "milestones.json"

# Flat, not age-gated -- see the module docstring. Mirrors every other
# `*-claims-dangling-milestone` sibling's own confidence exactly (0.8).
_DANGLING_CONFIDENCE = 0.8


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
    del now  # unused; kept for interface parity, see module docstring.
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
            if milestone is not None:
                excluded.append(GapCandidate(
                    slug=f"claimed-milestone-exists-{file.path}-{number}",
                    headline=f"Dropbox file {file.path}'s claimed milestone #{number} is real",
                    detail=(
                        f"'{file.path}' ({file.url}) claims milestone #{number} "
                        f"('{milestone.title}', state '{milestone.state}'); the milestone "
                        "exists. Whether the claim itself is TRUE is a different recipe's "
                        "seam, not this one's. No seam here."
                    ),
                    confidence=0.0,
                    evidence=[file.url, milestone.url],
                ))
                continue

            surfaced.append(GapCandidate(
                slug=f"dropbox-file-claims-dangling-milestone-{file.path}-{number}",
                headline=f"Dropbox file {file.path} claims milestone #{number}, which doesn't exist",
                detail=(
                    f"'{file.path}' ({file.url}) claims milestone #{number}, but no "
                    "milestone with that number exists at all."
                ),
                confidence=_DANGLING_CONFIDENCE,
                evidence=[file.url],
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
