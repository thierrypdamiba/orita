"""The hundred-nineteenth real seam recipe: a Notion page's own title+body
text claims a milestone shipped ("milestone #N" shipped/done/wrapped), but
the named milestone is still open.

The Notion-side twin of `calendar-event-claims-open-milestone`,
`commit-claims-open-milestone`, `email-claims-open-milestone`, and eleven
other `*-claims-open-milestone` siblings -- the fifteenth leg of that
family, and the fifth leg the `notion+github` toolkit's own `claims-*`
grid has grown, after `notion-page-dangling-reference` (the
hundred-fifteenth), `notion-page-claims-unfixed-issue` (the
hundred-sixteenth), `notion-page-claims-unmerged-pr` (the
hundred-seventeenth), and `notion-page-claims-dangling-milestone` (the
hundred-eighteenth) -- the exact recipe that hundred-eighteenth recipe's
own docstring and README/site catalog entries named by name
("`claims-open-milestone` remains the one leg still missing from the
Notion grid, named here rather than silently assumed closed") and left
open on purpose.

Before writing this file, every one of the 118 existing recipes' own
`recipe.json`s was grepped for its own `toolkit` field to confirm the gap
rather than assume it: `notion+github` names exactly four recipes today
(the four named above), and none of the four ever checks whether a
claimed-open milestone is actually still open -- the dangling-milestone
recipe explicitly excludes a claim naming a REAL milestone (open or
closed) at confidence 0.0, naming this exact gap as a future recipe's own
remit rather than silently treating it as covered.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim
-- the same shared "milestone #N" grammar every `*-claims-*-milestone`
sibling already imports -- rather than a sixteenth independently retyped
copy. Genuinely distinct from `notion-page-claims-dangling-milestone`:
that recipe's whole seam is a claimed milestone number that does not
exist at all; this recipe's whole seam is a claimed milestone number that
DOES exist and is still open. A single detector run only ever produces
one shape of gap for a given claim (a number either resolves to a real
milestone or it doesn't), so the two recipes never compete over the same
claim.

Read-only, MOCK ONLY, same as every recipe under CONTRIBUTING.md's law:
this module only ever reads two local fixture files (`pages.json`,
`milestones.json`), shaped like what a real `SearchPages`/`ListMilestones`
read would return. Neither scope is new: `SearchPages` has sat on
`SCOPES.md`'s table since `notion-page-dangling-reference` first opened
Notion as a read source, and `ListMilestones` has sat there since
`milestone-closed-never-released` first wrote the "milestone #N" grammar,
used by every milestone-claim recipe in this engine since. The-hand's
live gateway exposes zero Notion-read tools today -- the same WIP shape
every other non-GitHub/X toolkit in this engine already carries.

The seam: a "milestone #N" claim phrase inside a Notion page's own title
or body names a real milestone. If that milestone does not exist at all,
it is excluded here -- that is `notion-page-claims-dangling-milestone`'s
own seam, not this one's. If it exists and is closed, the claim was
simply true -- excluded, named not hidden. If it exists and is still
open, a Notion page already published and sitting there disagrees with
GitHub's own record, and nothing on either platform ever compares the
two. This never grades or blames whoever wrote the page -- CONTRIBUTING.md's
"No grading, ever" law, same as every recipe in this engine: the headline
names the gap between two records, not a person's error.

Confidence is age-gated by the page's own `last_edited_at` time, holding
`calendar-event-claims-open-milestone`'s and `email-claims-open-
milestone`'s identical 0.85/0.5 bar exactly -- not an independently
re-reasoned number just because the claim lives on a Notion page instead
of a calendar event or an email. A claim checked within 24 hours of the
page's own last edit might still be a race (the milestone actually
closing out moments after the page was last touched) rather than a
settled overclaim -- unlike `notion-page-claims-dangling-milestone`'s
flat 0.8, an open milestone really could close at any moment, so the
grace period means something here.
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
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "notion_page_claims_open_milestone"
DEFAULT_PAGES_FIXTURE = _FIXTURE_DIR / "pages.json"
DEFAULT_MILESTONES_FIXTURE = _FIXTURE_DIR / "milestones.json"

# A claim checked within this window of the page's own last edit may just
# be a race rather than a genuine, settled overclaim -- the identical bar
# every claims-open-milestone sibling already holds itself to.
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
    own `compute_gaps`. A claimed milestone is excluded, named not hidden,
    the moment a page makes no 'milestone #N' claim at all, the moment it
    names no real milestone at all, or the milestone it names is already
    closed -- everything left over (a shipped-it claim the milestone
    tracker itself contradicts) is surfaced, aged into a confidence
    rank() can honestly weigh."""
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
        # every claims-open-milestone sibling already holds.
        for number in dict.fromkeys(numbers):
            milestone = _find_milestone(number, milestones)
            if milestone is None:
                excluded.append(GapCandidate(
                    slug=f"claimed-milestone-not-found-{page.id}-{number}",
                    headline=f"Notion page {page.id} ('{page.title}') claims milestone #{number}, which doesn't exist",
                    detail=(
                        f"'{page.title}' ({page.url}) claims milestone #{number} shipped, but "
                        "no such milestone exists. No seam here (see "
                        "notion-page-claims-dangling-milestone)."
                    ),
                    confidence=0.0,
                    evidence=[page.url],
                ))
                continue

            if milestone.state == "closed":
                excluded.append(GapCandidate(
                    slug=f"claim-true-{page.id}-{number}",
                    headline=f"Notion page {page.id}'s claim about milestone #{number} holds",
                    detail=(
                        f"'{page.title}' ({page.url}) claims milestone #{number} "
                        f"('{milestone.title}') shipped; the milestone is closed. No seam here."
                    ),
                    confidence=0.0,
                    evidence=[page.url, milestone.url],
                ))
                continue

            age_hours = (now - page.last_edited_at).total_seconds() / 3600.0
            confidence = 0.85 if age_hours >= _STALE_HOURS else 0.5
            surfaced.append(GapCandidate(
                slug=f"notion-page-claims-open-milestone-{page.id}-{number}",
                headline=f"Notion page {page.id} ('{page.title}') claims milestone #{number} shipped, but it's still open",
                detail=(
                    f"'{page.title}' ({page.url}, last edited {page.last_edited_at.isoformat()}, "
                    f"{age_hours:.1f}h ago) claims milestone #{number} ('{milestone.title}') "
                    f"shipped; the milestone's real state is '{milestone.state}'."
                ),
                confidence=confidence,
                evidence=[page.url, milestone.url],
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
