"""The hundred-twenty-first real seam recipe, and the eighth toolkit this
engine has ever named (after github, x, gmail, google_calendar, slack,
linear, notion -- CONTRIBUTING.md's "New toolkits" section, the same
citation every toolkit before this one already gives). `RECIPES/notion-
page-claims-unfixed-issue/` (ROADMAP.md #2733, the hundred-sixteenth real
recipe) opened the claims-unfixed-issue family to a second non-GitHub/X
text surface; no recipe before this one has ever read a Dropbox file.

Same inbound shape as its claims-unfixed-issue siblings
(`release-claims-unfixed-issue`, `tweet-claims-unfixed-issue`,
`notion-page-claims-unfixed-issue`): extract every closing-keyword claim
(`fixes #N` / `closes #N` / `resolves #N`, both tenses) from a Dropbox
file's own text (its path + content, concatenated), and check the named
issue's real state. If the issue does not exist at all, that is a future
`dropbox-file-dangling-reference`'s own seam, not this one's -- excluded
here, named not hidden. If it exists and is closed, the file's claim was
simply true -- excluded, named not hidden. If it exists and is still
open, the file's own durable written record disagrees with reality: that
is the gap.

Reuses `seam_engine.closing_keywords.CLOSING_KEYWORD_RE` verbatim -- the
same shared grammar every claims-unfixed-issue sibling already imports
from there, rather than a sixth independently retyped copy of the
identical pattern drifting apart from the other five.

Asks the oath for one new scope: `SearchFileContent`, cleared by
`seam_engine.recipes.validate_recipe` the same two-part way every scope
in this engine is -- it matches the allowed `Search*` prefix and names no
forbidden write word. `ListIssues` already sits cleared on `SCOPES.md`'s
table from the GitHub row. This recipe is fixture-only, MOCK ONLY, same
WIP shape every other non-GitHub/X toolkit in this engine already
carries: the-hand's live gateway exposes zero Dropbox-read tools today
(no Dropbox app has ever been connected on the-hand's live gateway at
all, per `tools/arcade_app_watch.py`'s own durable log).

Confidence is age-gated by the file's own `last_modified_at`, holding
`notion-page-claims-unfixed-issue`'s identical 0.85/0.55 edit-grace-
window bar (24 hours) -- a Dropbox file, like a Notion page or an
ordinary GitHub issue comment, is a text surface its owner can still
edit at any time, so a claim caught within the grace window may simply
not have been fixed yet, scoring the lower bar (0.55) rather than the
higher one (0.85) a stale, unedited claim earns.

This never grades or blames whoever wrote the file -- CONTRIBUTING.md's
"No grading, ever" law, same as every recipe in this engine: the
headline names the gap between a written claim and the tracker's real
state, not a person's error.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from seam_engine.closing_keywords import CLOSING_KEYWORD_RE
from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
DEFAULT_FILES_FIXTURE = _HERE.parents[1] / "fixtures" / "dropbox_file_claims_unfixed_issue" / "files.json"
DEFAULT_ISSUES_FIXTURE = _HERE.parents[1] / "fixtures" / "dropbox_file_claims_unfixed_issue" / "issues.json"

# A claim checked within this window of the file's own last_modified_at
# may simply not have been fixed yet, not a settled overclaim -- holds
# notion-page-claims-unfixed-issue's own _EDIT_GRACE_WINDOW_HOURS exactly.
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
class Issue:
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


def load_issues(path: Path | None = None) -> list[Issue]:
    rows = _load_rows(path or DEFAULT_ISSUES_FIXTURE)
    return [
        Issue(number=r["number"], title=r["title"], state=r["state"], url=r["url"])
        for r in rows
    ]


def _claimed_issue_numbers(text: str) -> list[int]:
    return [int(n) for n in CLOSING_KEYWORD_RE.findall(text)]


def _find_issue(number: int, issues: list[Issue]) -> Issue | None:
    for issue in issues:
        if issue.number == number:
            return issue
    return None


def _confidence_for(last_modified_at: datetime, *, now: datetime) -> float:
    age_hours = (now - last_modified_at).total_seconds() / 3600.0
    return 0.85 if age_hours >= _EDIT_GRACE_WINDOW_HOURS else 0.55


def compute_gaps(
    files: list[DropboxFile], issues: list[Issue], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every sibling
    detector's own `compute_gaps`. A file naming no closing-keyword claim
    at all is excluded, named not hidden, the moment it has none; a
    claimed issue is excluded, named not hidden, the moment it names no
    real issue at all, or the issue it names is already closed --
    everything left over (a fix-claim the issue tracker itself
    contradicts) is surfaced, aged into a confidence score `rank()` can
    honestly weigh."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for file in files:
        numbers = _claimed_issue_numbers(file.text)
        if not numbers:
            excluded.append(GapCandidate(
                slug=f"no-claim-phrase-{file.path}",
                headline=f"Dropbox file {file.path} names no fixes/closes/resolves issue claim",
                detail=f"'{file.path}' ({file.url}) carries no closing-keyword reference. No seam here.",
                confidence=0.0,
                evidence=[file.url],
            ))
            continue

        # dict.fromkeys dedupes, order-preserving -- same precedent every
        # claims-unfixed-issue sibling already holds for a file naming the
        # same #N twice.
        for number in dict.fromkeys(numbers):
            issue = _find_issue(number, issues)
            if issue is None:
                excluded.append(GapCandidate(
                    slug=f"claimed-issue-not-found-{file.path}-{number}",
                    headline=f"Dropbox file {file.path} claims fixing #{number}, which doesn't exist",
                    detail=f"'{file.path}' ({file.url}) claims #{number} fixed, but no such issue "
                           f"exists. No seam here (a future dropbox-file-dangling-reference's own seam).",
                    confidence=0.0,
                    evidence=[file.url],
                ))
                continue

            if issue.state == "closed":
                excluded.append(GapCandidate(
                    slug=f"claim-true-{file.path}-{number}",
                    headline=f"Dropbox file {file.path}'s claim about #{number} holds",
                    detail=f"'{file.path}' ({file.url}) claims #{number} fixed; issue #{number} "
                           f"('{issue.title}') is closed. No seam here.",
                    confidence=0.0,
                    evidence=[file.url, issue.url],
                ))
                continue

            confidence = _confidence_for(file.last_modified_at, now=now)
            age_hours = (now - file.last_modified_at).total_seconds() / 3600.0
            surfaced.append(GapCandidate(
                slug=f"dropbox-file-claims-unfixed-issue-{file.path}-{number}",
                headline=f"Dropbox file {file.path} claims #{number} fixed, but #{number} is still open",
                detail=(
                    f"'{file.path}' ({file.url}, last modified {file.last_modified_at.isoformat()}, "
                    f"{age_hours:.1f}h ago) claims #{number} ('{issue.title}') fixed; "
                    f"the issue's real state is '{issue.state}'."
                ),
                confidence=confidence,
                evidence=[file.url, issue.url],
            ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    files_path: Path | None = None,
    issues_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every other
    recipe's own `run_recipe_scan` -- `source: "fixture"` is the honest WIP
    marker this recipe carries until the Hand's gateway carries a live
    `SearchFileContent`/`ListIssues` read for a connected Dropbox account
    and these two loaders are swapped for real calls. The detection logic
    does not change one line when that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    files = load_files(files_path)
    issues = load_issues(issues_path)
    surfaced, excluded = compute_gaps(files, issues, now=now)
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
