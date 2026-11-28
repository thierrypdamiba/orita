"""The hundred-seventeenth real seam recipe, and the PR-side twin of
notion-page-claims-unfixed-issue (ROADMAP.md #2731, the hundred-sixteenth
real recipe). That recipe's own docstring and README named this exact
boundary before anyone built it: "This recipe only ever checks the issue
tracker, not the PR tracker, by design, mirroring the family's existing
release-vs-tweet split between claims-unfixed-issue (issues) and
claims-unmerged-pr (PRs) -- a future notion-page-claims-unmerged-pr would
be the PR-side twin, not folded into this one." This recipe is that
future hour, built -- and the answer to issue #7, "good first issue:
write a seam recipe nobody's built yet," the same standing invitation
notion-page-dangling-reference and notion-page-claims-unfixed-issue each
answered before it.

Same inbound shape as its Notion siblings: extract every "ships #N" /
"includes #N" / "merges #N" / "via #N" claim phrase from a Notion page's
own text (title + body, concatenated the same way both of its siblings
already do) and check the named pull request's real state. If the PR
does not exist at all, that is a future Notion-side dangling-reference-
for-PRs recipe's own seam (today's notion-page-dangling-reference checks
a bare `#N` against BOTH trackers already, so a claim-phrase number that
resolves to neither is excluded here, named not hidden, not re-litigated
as a dangling reference under this recipe's own name). If it exists and
is merged, the page's claim was simply true -- excluded, named not
hidden. If it exists and is NOT merged (still open, or closed without
merging), the page's own durable written record disagrees with GitHub's
real record, and nothing on either platform ever compares the two.

Reuses `seam_engine.pr_claims.claimed_pr_numbers` verbatim -- the same
shared "ships/includes/merges/via #N" grammar every other
`*-claims-unmerged-pr` sibling (mention, tweet, issue-comment,
review-comment, milestone, readme, release, commit, slack-message,
linear-comment) already imports from there, including its own negation
guard (task 613's fix: "does not ship #N" is correctly read as no claim
at all, not a false positive) -- rather than a twelfth independently
retyped copy of the identical pattern.

Asks the oath for no new scope: `SearchPages` and `ListPullRequests` both
already sit cleared on `SCOPES.md`'s table -- `SearchPages` was added by
notion-page-dangling-reference, and `ListPullRequests` already sits
cleared under the `github` row, used by nearly every recipe in this
engine that reads the PR tracker. This recipe is fixture-only, MOCK ONLY,
same WIP shape every other non-GitHub/X toolkit in this engine already
carries: the-hand's live gateway exposes zero Notion-read tools today.

Confidence is age-gated by the page's own `last_edited_at`, holding
notion-page-claims-unfixed-issue's and notion-page-dangling-reference's
identical 0.85/0.55 edit-grace-window bar (24 hours) -- NOT
slack-message-claims-unmerged-pr's/mention-claims-unmerged-pr's 0.85/0.5
bar for a surface that is posted once and stands. A Notion page, unlike
a Slack message or a tweet, is a text surface its own author can still
edit at any time, so a claim caught within the grace window may simply
not have been fixed yet, scoring the lower bar (0.55, below the 0.70
confidence bar, weighed in the tail not hidden) rather than the higher
one (0.85) a stale, unedited claim earns -- the identical reasoning both
Notion siblings already give for picking 0.55 over the posted-once
surfaces' 0.5.

This never grades or blames whoever wrote the page -- CONTRIBUTING.md's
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

from seam_engine.pr_claims import claimed_pr_numbers as _claimed_pr_numbers
from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "notion_page_claims_unmerged_pr"
DEFAULT_PAGES_FIXTURE = _FIXTURE_DIR / "pages.json"
DEFAULT_PULLS_FIXTURE = _FIXTURE_DIR / "pulls.json"

# A claim checked within this window of the page's own last_edited_at may
# simply not have been fixed yet, not a settled overclaim -- holds
# notion-page-claims-unfixed-issue's and notion-page-dangling-reference's
# own _EDIT_GRACE_WINDOW_HOURS exactly.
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
class NotionPage:
    id: str
    title: str
    author: str
    text: str
    last_edited_at: datetime
    url: str


@dataclass
class PullRequest:
    number: int
    title: str
    state: str
    merged: bool
    url: str


def load_pages(path: Path | None = None) -> list[NotionPage]:
    rows = _load_rows(path or DEFAULT_PAGES_FIXTURE)
    return [
        NotionPage(
            id=r["id"], title=r["title"], author=r["author"],
            text=r["text"], last_edited_at=_parse_ts(r["last_edited_at"]), url=r["url"],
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


def _confidence_for(last_edited_at: datetime, *, now: datetime) -> float:
    age_hours = (now - last_edited_at).total_seconds() / 3600.0
    return 0.85 if age_hours >= _EDIT_GRACE_WINDOW_HOURS else 0.55


def compute_gaps(
    pages: list[NotionPage], pulls: list[PullRequest], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every sibling
    detector's own `compute_gaps`. A page naming no claim phrase at all
    is excluded, named not hidden, the moment it has none; a claimed PR
    is excluded, named not hidden, the moment it names no real PR at all,
    or the PR it names is already merged -- everything left over (a
    shipped-it claim the PR tracker itself contradicts) is surfaced,
    aged into a confidence score `rank()` can honestly weigh."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for page in pages:
        numbers = _claimed_pr_numbers(page.text)
        if not numbers:
            excluded.append(GapCandidate(
                slug=f"no-claim-phrase-{page.id}",
                headline=f"Notion page {page.id} names no ships/includes/merges/via PR claim",
                detail=f"'{page.title}' ({page.url}) carries no claim-phrase reference. No seam here.",
                confidence=0.0,
                evidence=[page.url],
            ))
            continue

        # dict.fromkeys dedupes, order-preserving -- same precedent every
        # claims-unmerged-pr sibling already holds for a page naming the
        # same #N twice.
        for number in dict.fromkeys(numbers):
            pull = _find_pull(number, pulls)
            if pull is None:
                excluded.append(GapCandidate(
                    slug=f"claimed-pr-not-found-{page.id}-{number}",
                    headline=f"Notion page {page.id} claims shipping #{number}, which doesn't exist",
                    detail=f"'{page.title}' ({page.url}) claims #{number} shipped, but no such pull "
                           f"request exists. No seam here (a future Notion-side dangling-reference-"
                           f"for-PRs recipe's own seam, not this one's).",
                    confidence=0.0,
                    evidence=[page.url],
                ))
                continue

            if pull.merged:
                excluded.append(GapCandidate(
                    slug=f"claim-true-{page.id}-{number}",
                    headline=f"Notion page {page.id}'s claim about #{number} holds",
                    detail=f"'{page.title}' ({page.url}) claims #{number} shipped; pull request "
                           f"#{number} ('{pull.title}') is merged. No seam here.",
                    confidence=0.0,
                    evidence=[page.url, pull.url],
                ))
                continue

            confidence = _confidence_for(page.last_edited_at, now=now)
            age_hours = (now - page.last_edited_at).total_seconds() / 3600.0
            surfaced.append(GapCandidate(
                slug=f"notion-page-claims-unmerged-pr-{page.id}-{number}",
                headline=f"Notion page {page.id} claims #{number} shipped, but #{number} isn't merged",
                detail=(
                    f"'{page.title}' ({page.url}, last edited {page.last_edited_at.isoformat()}, "
                    f"{age_hours:.1f}h ago) claims #{number} ('{pull.title}') shipped; "
                    f"the pull request's real state is '{pull.state}', merged={pull.merged}."
                ),
                confidence=confidence,
                evidence=[page.url, pull.url],
            ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    pages_path: Path | None = None,
    pulls_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every other
    recipe's own `run_recipe_scan` -- `source: "fixture"` is the honest WIP
    marker this recipe carries until the Hand's gateway carries a live
    `SearchPages`/`ListPullRequests` read for a connected Notion workspace
    and these two loaders are swapped for real calls. The detection logic
    does not change one line when that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    pages = load_pages(pages_path)
    pulls = load_pulls(pulls_path)
    surfaced, excluded = compute_gaps(pages, pulls, now=now)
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
