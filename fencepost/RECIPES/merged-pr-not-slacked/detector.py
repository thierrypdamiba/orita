"""The hundred-twenty-eighth real seam recipe: a pull request merges into
`main`, but no message in the connected Slack workspace's own channel
history ever names its number.

The Slack-side twin of `merged-pr-not-tweeted` (ROADMAP.md #665, the
twentieth real recipe): that recipe watches a merged PR against the
connected X account's recent tweets by exact PR-number substring match;
this one watches the identical silence against the connected Slack
workspace's own channel history instead. `milestone-closed-not-slacked`
(ROADMAP.md #2880, the hundred-twentieth real recipe) was the first to
bring the "GitHub shipped, a non-X toolkit stayed silent" shape to Slack,
for a MILESTONE's own close; its own docstring named the general shape
and left the rest of the grid open on purpose ("the first recipe to read
the reverse direction... for a toolkit other than X"). `merged-pr-not-
tweeted`'s own docstring already explains why the PR-level leg matters
independently of the milestone-level one: "most merged PRs in this
town's own history never get wrapped in [a release or milestone] at
all" -- so a PR can merge, never get wrapped in a milestone, and still
never be named in Slack, a gap `milestone-closed-not-slacked` cannot see
because it only ever reads milestones. This recipe closes that cell: the
PR-granularity leg of the "shipped, never Slacked" family, the Slack
sibling issue #7 invited and `milestone-closed-not-slacked` itself never
claimed to finish alone.

Reuses `seam_engine.mention_number.number_mentioned` verbatim -- the same
shared "bare `#N`, digit-boundary guarded" grammar `merged-pr-not-tweeted`
and `issue-closed-not-tweeted` already import from there, rather than a
third independently typed copy of the exact regex `mention_number.py`'s
own docstring already tells the story of going wrong twice. Matching a
PR's number against Slack message text is the identical "digit-boundary,
not keyword-claim" shape `merged-pr-not-tweeted` chose over a "ships #N"
claim-phrase match, since a Slack announcement of a merge is just as
likely to read "shipped! #4210" or "#4210 is live" as any fixed verb --
the bare-number law is the honest one here, not milestone-closed-not-
slacked's "milestone #N" claim phrase (a milestone's own close is
announced BY NUMBER-AND-WORD because "milestone" disambiguates it from
an issue or PR sharing the same number space; a merged PR has no such
collision to guard against inside a Slack message, the same reasoning
`merged-pr-not-tweeted` already settled for the X side).

GitHub+Slack, following `milestone-closed-not-slacked`'s own "github+
slack"/"slack+github" convention. Both scopes already sit on `SCOPES.md`'s
cleared oath table under their own toolkit rows (`ListPullRequests` from
every merged-PR recipe already in this engine; `SearchChannelMessages`
from `slack-message-claims-unfixed-issue`, the first recipe to clear it,
and reused since by every `slack-message-claims-*` sibling and by
`milestone-closed-not-slacked`) -- no new scope wiring anywhere in this
recipe.

A PR that never merged (still open, or closed without merging) is not in
scope at all -- there is nothing shipped yet to announce, the identical
front-door exclusion `merged-pr-not-tweeted` and `merged-pr-never-
released` both already draw.

Read-only, MOCK ONLY, same as every recipe under CONTRIBUTING.md's law:
this module only ever reads two local fixture files (`pulls.json`,
`messages.json`), shaped like what a real `ListPullRequests`/
`SearchChannelMessages` read would return. This recipe asks Arcade for
nothing new.

Confidence is age-gated, mirroring `merged-pr-not-tweeted`'s own
24-hour announce window exactly: a merge with no matching Slack message
within `_ANNOUNCE_WINDOW_HOURS` scores 0.55 (below the 0.70 bar, shown as
a weighed coincidence in the tail, not hidden -- a human may simply not
have posted yet). At or past the window with still no match, it scores a
flat 0.85 -- a digit-boundary number match is unambiguous, no keyword
fuzziness to misfire on. A PR matched to a Slack message is excluded at
confidence 0.0, named not hidden -- the claim was kept.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from seam_engine.mention_number import number_mentioned
from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "merged_pr_not_slacked"
DEFAULT_PULLS_FIXTURE = _FIXTURE_DIR / "pulls.json"
DEFAULT_MESSAGES_FIXTURE = _FIXTURE_DIR / "messages.json"

# A merge announced within this window of merging is not yet a gap --
# a human may simply not have posted to Slack yet. Holds merged-pr-not-
# tweeted's own 24-hour announce window exactly -- a Slack channel
# message is exactly as durable and readable-later as a tweet once
# posted, the same reasoning milestone-closed-not-slacked's own docstring
# already gives for holding its X-side twin's bar.
_ANNOUNCE_WINDOW_HOURS = 24.0


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class MergedPull:
    id: str
    number: int
    title: str
    merged_at: datetime
    url: str


@dataclass
class SlackMessage:
    id: str
    channel: str
    author: str
    text: str
    ts: datetime
    url: str


def _load_rows(path: Path) -> list[Any]:
    rows = json.loads(Path(path).read_text())
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a JSON list, got {type(rows).__name__}")
    return rows


def load_merged_pulls(path: Path | None = None) -> list[MergedPull]:
    """Only rows whose `state` reads `merged` become candidates at all --
    an open or closed-unmerged PR has nothing shipped yet to announce, the
    same front-door exclusion every merged-PR recipe before this one draws."""
    rows = _load_rows(path or DEFAULT_PULLS_FIXTURE)
    return [
        MergedPull(
            id=r["id"], number=r["number"], title=r["title"],
            merged_at=_parse_ts(r["merged_at"]), url=r["url"],
        )
        for r in rows
        if r.get("state") == "merged" and r.get("merged_at")
    ]


def load_messages(path: Path | None = None) -> list[SlackMessage]:
    rows = _load_rows(path or DEFAULT_MESSAGES_FIXTURE)
    return [
        SlackMessage(
            id=r["id"], channel=r["channel"], author=r["author"], text=r["text"],
            ts=_parse_ts(r["ts"]), url=r["url"],
        )
        for r in rows
    ]


def _find_announcing_message(number: int, messages: list[SlackMessage]) -> SlackMessage | None:
    # Digit-boundary match, shared with merged-pr-not-tweeted's own
    # identical seam via seam_engine.mention_number (the module
    # mention_number.py's own docstring describes being written to stop
    # a THIRD hand-retyped copy of this exact regex, not a second).
    for message in messages:
        if number_mentioned(message.text, number):
            return message
    return None


def compute_gaps(
    pulls: list[MergedPull], messages: list[SlackMessage], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape every recipe before this
    one returns. A merged PR is excluded, named not hidden, the moment a
    Slack message's text names its number; everything left over (never
    mentioned) is surfaced, aged into a confidence score `rank()` can
    honestly weigh."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for pull in pulls:
        message = _find_announcing_message(pull.number, messages)
        if message is not None:
            excluded.append(GapCandidate(
                slug=f"merged-pr-slacked-{pull.number}",
                headline=f"#{pull.number} was named in Slack",
                detail=f"'{pull.title}' (#{pull.number}) is named in {message.url}. No seam here.",
                confidence=0.0,
                evidence=[pull.url, message.url],
            ))
            continue

        age_hours = (now - pull.merged_at).total_seconds() / 3600.0
        confidence = 0.85 if age_hours >= _ANNOUNCE_WINDOW_HOURS else 0.55
        surfaced.append(GapCandidate(
            slug=f"merged-pr-not-slacked-{pull.number}",
            headline=f"#{pull.number} merged, no Slack message has ever named it",
            detail=(
                f"'{pull.title}' (#{pull.number}) merged {pull.merged_at.isoformat()} "
                f"({age_hours:.1f}h ago); no Slack channel message read so far names it."
            ),
            confidence=confidence,
            evidence=[pull.url],
        ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    pulls_path: Path | None = None,
    messages_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every recipe before
    this one -- `source: "fixture"` is the honest WIP marker this recipe
    carries until the Hand's gateway carries a live `ListPullRequests`/
    `SearchChannelMessages` read and these two loaders are swapped for
    real reads. The detection logic does not change when that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    pulls = load_merged_pulls(pulls_path)
    messages = load_messages(messages_path)
    surfaced, excluded = compute_gaps(pulls, messages, now=now)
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
