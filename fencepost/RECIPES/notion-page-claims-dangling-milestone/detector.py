"""The hundred-eighteenth real seam recipe: a Notion page's own title+body
text invokes a real "milestone #N" claim phrase, but no milestone with
that number exists at all.

The Notion-side twin of `calendar-event-claims-dangling-milestone`,
`commit-claims-dangling-milestone`, `email-claims-dangling-milestone`,
`issue-body-claims-dangling-milestone`, `issue-comment-claims-dangling-
milestone`, `linear-comment-claims-dangling-milestone`, `mention-claims-
dangling-milestone`, `milestone-claims-dangling-milestone`, `readme-
claims-dangling-milestone`, `release-claims-dangling-milestone`,
`repo-description-claims-dangling-milestone`, `review-comment-claims-
dangling-milestone`, `slack-message-claims-dangling-milestone`, and
`tweet-claims-dangling-milestone` -- the fifteenth leg of that family, and
the fourth leg the Notion toolkit's own `claims-*` grid has grown (after
`notion-page-dangling-reference`, the hundred-fifteenth real recipe;
`notion-page-claims-unfixed-issue`, the hundred-sixteenth; and
`notion-page-claims-unmerged-pr`, the hundred-seventeenth).

Before writing this file, every one of the 117 existing recipes' own
`recipe.json`s was grepped for its own `toolkit` field to confirm the gap
rather than assume it: `notion+github` names exactly three recipes today
(the three named above), and none of them ever reads a "milestone #N"
claim phrase, and none of them ever opens `ListMilestones`. Notion is the
newer toolkit here, same shape Calendar was the hour
`calendar-event-claims-dangling-milestone` closed the identical gap for
it: three legs grown so far (dangling-reference, claims-unfixed-issue,
claims-unmerged-pr), not five. This recipe closes the fourth
(`claims-dangling-milestone`); `claims-open-milestone` remains the one
leg still missing from the Notion grid, named here rather than silently
assumed closed, left for whoever answers next.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim
-- the same shared "milestone #N" grammar every `*-claims-*-milestone`
sibling already imports (negation guard included: task 613's fix means
"we haven't hit milestone #N yet" correctly extracts no claim at all,
not a false one) -- rather than a copy retyped a second time for the
Notion toolkit specifically.

Asks the oath for no new scope: `SearchPages` and `ListMilestones` both
already sit cleared on `SCOPES.md`'s table -- `SearchPages` since
`notion-page-dangling-reference` first opened Notion as a read source,
`ListMilestones` since `milestone-closed-never-released` first wrote the
"milestone #N" grammar, used by every milestone-claim recipe in this
engine since. Fixture-only, MOCK ONLY, same WIP shape every other
non-GitHub/X toolkit in this engine already carries: the-hand's live
gateway exposes zero Notion-read tools today.

The seam: a "milestone #N" claim phrase inside a Notion page's own title
or body names a milestone number that does not exist at all. If the
number DOES resolve to a real milestone -- open or closed, this recipe
does not care which -- the claim is excluded here, named not hidden:
whether that claim is TRUE is a future `notion-page-claims-open-
milestone`'s own seam, not this one's. A page with no "milestone #N"
claim phrase at all (a bare `#N` aside, prose that explicitly denies a
milestone being hit, or no claim-relevant text) produces no candidate.
This never grades or blames whoever wrote the page -- CONTRIBUTING.md's
"No grading, ever" law, same as every recipe in this engine.

Confidence is flat (0.8), not age-gated -- mirrors every other
`*-claims-dangling-milestone` sibling's own reasoning (including
`calendar-event-claims-dangling-milestone`'s and `email-claims-dangling-
milestone`'s shared explanation for why NOT to reuse `notion-page-claims-
unfixed-issue`'s own 24-hour age-gated 0.85/0.55 bar here): an OPEN
milestone could close at any moment, so a fresh claim about an open one
might just be a race the page hasn't caught up to yet -- but a milestone
number that does not exist right now will not spontaneously start
existing later no matter how long the page sits un-re-edited, so there is
no grace period that means anything here.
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
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "notion_page_claims_dangling_milestone"
DEFAULT_PAGES_FIXTURE = _FIXTURE_DIR / "pages.json"
DEFAULT_MILESTONES_FIXTURE = _FIXTURE_DIR / "milestones.json"

# Flat, not age-gated -- see the module docstring. Mirrors every other
# `*-claims-dangling-milestone` sibling's own `_DANGLING_CONFIDENCE`
# exactly (0.8): a nonexistent milestone number will not spontaneously
# start existing, whatever the age of the page naming it.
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
class NotionPage:
    id: str
    title: str
    author: str
    text: str
    last_edited_at: datetime
    url: str


@dataclass
class Milestone:
    number: int
    title: str
    state: str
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
    pages: list[NotionPage], milestones: list[Milestone], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every other recipe's
    own `compute_gaps`. A page naming no 'milestone #N' claim phrase at
    all is excluded, named not hidden. A claimed milestone is excluded,
    named not hidden, the moment it names a real milestone (open or
    closed, this recipe does not care which) -- everything left over (a
    claimed milestone number with no real milestone behind it at all) is
    surfaced at a flat confidence."""
    del now  # unused; kept for interface parity, see module docstring.
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for page in sorted(pages, key=lambda p: p.id):
        numbers = _claimed_milestone_numbers(page.text)
        if not numbers:
            excluded.append(GapCandidate(
                slug=f"no-claim-phrase-{page.id}",
                headline=f"Notion page {page.id} ('{page.title}') names no milestone claim",
                detail=(
                    f"'{page.title}' ({page.url}) carries no 'milestone #N' claim phrase "
                    "(or only a negated one). No seam here."
                ),
                confidence=0.0,
                evidence=[page.url],
            ))
            continue

        # dict.fromkeys dedupes, order-preserving: a page naming the same
        # #N twice must not produce two identical GapCandidates that tie
        # each other out of rank()'s SEPARATION_MARGIN, the same guard
        # every dangling-milestone sibling already holds.
        for number in dict.fromkeys(numbers):
            milestone = _find_milestone(number, milestones)
            if milestone is not None:
                excluded.append(GapCandidate(
                    slug=f"claimed-milestone-exists-{page.id}-{number}",
                    headline=f"Notion page {page.id}'s claimed milestone #{number} is real",
                    detail=(
                        f"'{page.title}' ({page.url}) claims milestone #{number} "
                        f"('{milestone.title}', state '{milestone.state}'); the milestone "
                        "exists. Whether the claim itself is TRUE is a different recipe's "
                        "seam, not this one's. No seam here."
                    ),
                    confidence=0.0,
                    evidence=[page.url, milestone.url],
                ))
                continue

            surfaced.append(GapCandidate(
                slug=f"notion-page-claims-dangling-milestone-{page.id}-{number}",
                headline=f"Notion page {page.id} ('{page.title}') claims milestone #{number}, which doesn't exist",
                detail=(
                    f"'{page.title}' ({page.url}) claims milestone #{number}, but no "
                    "milestone with that number exists at all. A Notion page renders the "
                    "number as plain text regardless; nothing on either platform ever "
                    "checks a 'milestone #N' claim phrase inside a page against the real "
                    "milestone tracker."
                ),
                confidence=_DANGLING_CONFIDENCE,
                evidence=[page.url],
            ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    pages_path: Path | None = None,
    milestones_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every other
    recipe's own `run_recipe_scan` -- `source: "fixture"` is the honest WIP
    marker this recipe carries until the Hand's gateway carries a live
    `SearchPages`/`ListMilestones` read for a connected Notion workspace and
    these two loaders are swapped for real calls. The detection logic does
    not change one line when that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    pages = load_pages(pages_path)
    milestones = load_milestones(milestones_path)
    surfaced, excluded = compute_gaps(pages, milestones, now=now)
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
