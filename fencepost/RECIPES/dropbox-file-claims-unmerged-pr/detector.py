"""The hundred-twenty-second real seam recipe, and the PR-side twin of
dropbox-file-claims-unfixed-issue (ROADMAP.md #2911, the hundred-
twenty-first real recipe). That recipe's own docstring and README named
this exact boundary before anyone built it: "This recipe only ever
checks the issue tracker, not the PR tracker, by design, mirroring the
family's existing release-vs-tweet split between claims-unfixed-issue
(issues) and claims-unmerged-pr (PRs) -- a future dropbox-file-claims-
unmerged-pr would be the PR-side twin, not folded into this one." This
recipe is that future hour, built, in the same sitting -- the second leg
the Dropbox toolkit's own claims-* grid has grown.

Same inbound shape as its siblings (`notion-page-claims-unmerged-pr`,
`tweet-claims-unmerged-pr`, `release-claims-unmerged-pr`): extract every
"ships #N" / "includes #N" / "merges #N" / "via #N" claim phrase from a
Dropbox file's own text and check the named pull request's real state.
If the PR does not exist at all, that is a future Dropbox-side dangling-
reference-for-PRs recipe's own seam, not this one's -- excluded here,
named not hidden. If it exists and is merged, the file's claim was
simply true -- excluded, named not hidden. If it exists and is NOT
merged (still open, or closed without merging), the file's own durable
written record disagrees with GitHub's real record, and nothing on
either platform ever compares the two.

Reuses `seam_engine.pr_claims.claimed_pr_numbers` verbatim -- the same
shared "ships/includes/merges/via #N" grammar every other
`*-claims-unmerged-pr` sibling already imports from there, including its
own negation guard, rather than a thirteenth independently retyped copy.

Asks the oath for no new scope beyond what `dropbox-file-claims-unfixed-
issue` already cleared: `SearchFileContent` sits on `SCOPES.md`'s table
since that recipe, and `ListPullRequests` already sits cleared under the
`github` row, used by nearly every recipe in this engine that reads the
PR tracker. Fixture-only, MOCK ONLY, same WIP shape every other non-
GitHub/X toolkit in this engine already carries.

Confidence is age-gated by the file's own `last_modified_at`, holding
dropbox-file-claims-unfixed-issue's and notion-page-claims-unmerged-pr's
identical 0.85/0.55 edit-grace-window bar (24 hours) -- NOT slack-
message-claims-unmerged-pr's/mention-claims-unmerged-pr's 0.85/0.5 bar
for a surface that is posted once and stands. A Dropbox file, like a
Notion page, is a text surface its own owner can still edit at any time,
so a claim caught within the grace window may simply not have been
fixed yet, scoring the lower bar (0.55) rather than the higher one
(0.85) a stale, unedited claim earns.

This never grades or blames whoever wrote the file -- CONTRIBUTING.md's
"No grading, ever" law, same as every recipe in this engine.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from seam_engine.pr_claims import claimed_pr_numbers as _claimed_pr_numbers
from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "dropbox_file_claims_unmerged_pr"
DEFAULT_FILES_FIXTURE = _FIXTURE_DIR / "files.json"
DEFAULT_PULLS_FIXTURE = _FIXTURE_DIR / "pulls.json"

# A claim checked within this window of the file's own last_modified_at
# may simply not have been fixed yet, not a settled overclaim -- holds
# dropbox-file-claims-unfixed-issue's own _EDIT_GRACE_WINDOW_HOURS exactly.
_EDIT_GRACE_WINDOW_HOURS = 24.0


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _load_rows(path: Path) -> list[Any]:
    """Refuses a syntactically valid but non-list payload with a named
    error, the same guard every sibling detector's own `_load_rows`
    holds."""
    rows = json.loads(Path(path).read_text())
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a JSON list, got {type(rows).__name__}")
    return rows


@dataclass
class DropboxFile:
    path: str
    owner: str
    text: str
    last_modified_at: datetime
    url: str


@dataclass
class PullRequest:
    number: int
    title: str
    state: str
    merged: bool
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


def load_pulls(path: Path | None = None) -> list[PullRequest]:
    rows = _load_rows(path or DEFAULT_PULLS_FIXTURE)
    return [
        PullRequest(number=r["number"], title=r["title"], state=r["state"], merged=r["merged"], url=r["url"])
        for r in rows
    ]


def _find_pull(number: int, pulls: list[PullRequest]) -> PullRequest | None:
    for pr in pulls:
        if pr.number == number:
            return pr
    return None


def _confidence_for(last_modified_at: datetime, *, now: datetime) -> float:
    age_hours = (now - last_modified_at).total_seconds() / 3600.0
    return 0.85 if age_hours >= _EDIT_GRACE_WINDOW_HOURS else 0.55


def compute_gaps(
    files: list[DropboxFile], pulls: list[PullRequest], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every sibling
    detector's own `compute_gaps`."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for file in files:
        numbers = _claimed_pr_numbers(file.text)
        if not numbers:
            excluded.append(GapCandidate(
                slug=f"no-claim-phrase-{file.path}",
                headline=f"Dropbox file {file.path} names no ships/includes/merges/via PR claim",
                detail=f"'{file.path}' ({file.url}) carries no claim-phrase reference. No seam here.",
                confidence=0.0,
                evidence=[file.url],
            ))
            continue

        for number in dict.fromkeys(numbers):
            pull = _find_pull(number, pulls)
            if pull is None:
                excluded.append(GapCandidate(
                    slug=f"claimed-pr-not-found-{file.path}-{number}",
                    headline=f"Dropbox file {file.path} claims shipping #{number}, which doesn't exist",
                    detail=f"'{file.path}' ({file.url}) claims #{number} shipped, but no such pull "
                           f"request exists. No seam here (a future Dropbox-side dangling-reference-"
                           f"for-PRs recipe's own seam, not this one's).",
                    confidence=0.0,
                    evidence=[file.url],
                ))
                continue

            if pull.merged:
                excluded.append(GapCandidate(
                    slug=f"claim-true-{file.path}-{number}",
                    headline=f"Dropbox file {file.path}'s claim about #{number} holds",
                    detail=f"'{file.path}' ({file.url}) claims #{number} shipped; pull request "
                           f"#{number} ('{pull.title}') is merged. No seam here.",
                    confidence=0.0,
                    evidence=[file.url, pull.url],
                ))
                continue

            confidence = _confidence_for(file.last_modified_at, now=now)
            age_hours = (now - file.last_modified_at).total_seconds() / 3600.0
            surfaced.append(GapCandidate(
                slug=f"dropbox-file-claims-unmerged-pr-{file.path}-{number}",
                headline=f"Dropbox file {file.path} claims #{number} shipped, but #{number} isn't merged",
                detail=(
                    f"'{file.path}' ({file.url}, last modified {file.last_modified_at.isoformat()}, "
                    f"{age_hours:.1f}h ago) claims #{number} ('{pull.title}') shipped; "
                    f"the pull request's real state is '{pull.state}', merged={pull.merged}."
                ),
                confidence=confidence,
                evidence=[file.url, pull.url],
            ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    files_path: Path | None = None,
    pulls_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every other
    recipe's own `run_recipe_scan`."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    files = load_files(files_path)
    pulls = load_pulls(pulls_path)
    surfaced, excluded = compute_gaps(files, pulls, now=now)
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
