"""The hundred-twentieth real seam recipe: a milestone closed, but no
Slack channel message ever named it.

The Slack-side twin of `milestone-closed-not-tweeted` (ROADMAP.md #390,
the nineteenth real recipe and the first X-side "github event, never
announced" leg): that recipe watches a GitHub milestone close with no
tweet from the connected X account ever naming it in a "milestone #N"
claim. Every one of `issue-closed-not-tweeted`, `merged-pr-not-tweeted`,
`milestone-closed-not-tweeted`, `readme-credited-not-thanked`, and
`release-not-tweeted` already proved this "github shipped, X stayed
silent" shape for X specifically -- none of them has a twin for Slack,
Gmail, Google Calendar, or Linear, even though every one of those four
toolkits already has its OTHER leg built (a message/page/event/comment
FROM that toolkit claiming a stale github state -- see
`slack-message-claims-open-milestone` and its four siblings). This recipe
closes the Slack cell of that open grid, issue #7's own standing
invitation ("write a seam recipe nobody's built yet"), not all four at
once.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim
-- the same shared "milestone #N" grammar `milestone-closed-not-tweeted`,
`slack-message-claims-open-milestone`, and four other recipes already
import from there, rather than a seventh independently typed copy
drifting apart from the rest.

Read-only, MOCK ONLY, same as every recipe under CONTRIBUTING.md's law:
this module only ever reads two local fixture files (`milestones.json`,
`messages.json`), shaped like what a real `ListMilestones`/
`SearchChannelMessages` read would return. Both scopes already sit on
`SCOPES.md`'s cleared oath table -- `ListMilestones` under the `github`
row (used by every milestone-claim recipe already in this engine),
`SearchChannelMessages` under the `slack` row (cleared when
`slack-message-claims-unfixed-issue` first asked for it). This recipe
asks Arcade for nothing new.

The seam: a milestone closes, but no Slack channel message read so far
ever names it in a "milestone #N" claim. A milestone still open has
nothing for a message to have missed yet -- excluded, named not hidden.
A milestone named by at least one message, at any point in the
read-so-far history, was announced in the channel -- excluded too.
Everything left over -- a closed milestone no Slack message has ever
named -- is the gap, aged by how long it has sat unannounced, the exact
`milestone-closed-not-tweeted` shape, one toolkit over.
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
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "milestone_closed_not_slacked"
DEFAULT_MILESTONES_FIXTURE = _FIXTURE_DIR / "milestones.json"
DEFAULT_MESSAGES_FIXTURE = _FIXTURE_DIR / "messages.json"

# Holds milestone-closed-not-tweeted's own 24-hour announce window exactly
# -- a Slack channel message is exactly as durable and readable-later as a
# tweet once posted, the same reasoning slack-message-claims-open-
# milestone's own docstring already gives for holding its X-side twin's
# bar, no independently re-derived number.
_ANNOUNCE_WINDOW_HOURS = 24.0


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class Milestone:
    number: int
    title: str
    state: str
    closed_at: datetime | None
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


def load_milestones(path: Path | None = None) -> list[Milestone]:
    rows = _load_rows(path or DEFAULT_MILESTONES_FIXTURE)
    return [
        Milestone(
            number=r["number"], title=r["title"], state=r["state"],
            closed_at=_parse_ts(r["closed_at"]) if r.get("closed_at") else None,
            url=r["url"],
        )
        for r in rows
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


def _announcing_messages_by_number(messages: list[SlackMessage]) -> dict[int, list[SlackMessage]]:
    """Every Slack message, across the whole read-so-far history, that
    names a given milestone number via a 'milestone #N' claim -- not just
    the newest one. A milestone only needs ONE message to have ever named
    it to be cleared."""
    announced: dict[int, list[SlackMessage]] = {}
    for message in messages:
        for number in _claimed_milestone_numbers(message.text):
            announced.setdefault(number, []).append(message)
    return announced


def compute_gaps(
    milestones: list[Milestone], messages: list[SlackMessage], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every other recipe's
    own `compute_gaps`. A milestone is excluded, named not hidden, the
    moment it is still open, or at least one Slack message across the
    whole history read so far has already named it. Everything left over
    -- a closed milestone no message has ever named -- is surfaced, aged
    into a confidence score `rank()` can honestly weigh."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []
    announced = _announcing_messages_by_number(messages)

    for milestone in milestones:
        if milestone.state != "closed":
            excluded.append(GapCandidate(
                slug=f"milestone-not-closed-{milestone.number}",
                headline=f"Milestone #{milestone.number} is still open",
                detail=f"'{milestone.title}' reads state={milestone.state}. No seam here.",
                confidence=0.0,
                evidence=[milestone.url],
            ))
            continue

        if milestone.closed_at is None:
            excluded.append(GapCandidate(
                slug=f"milestone-closed-no-timestamp-{milestone.number}",
                headline=f"Milestone #{milestone.number} closed with no close timestamp",
                detail=(
                    f"'{milestone.title}' reads state=closed but carries no closed_at timestamp -- "
                    "a malformed record, not an open milestone."
                ),
                confidence=0.0,
                evidence=[milestone.url],
            ))
            continue

        announcing_messages = announced.get(milestone.number, [])
        if announcing_messages:
            message = announcing_messages[0]
            excluded.append(GapCandidate(
                slug=f"milestone-slacked-{milestone.number}",
                headline=f"Milestone #{milestone.number} was already named in Slack",
                detail=(
                    f"'{milestone.title}' (#{milestone.number}) is named in "
                    f"{message.url}. No seam here."
                ),
                confidence=0.0,
                evidence=[milestone.url, message.url],
            ))
            continue

        age_hours = (now - milestone.closed_at).total_seconds() / 3600.0
        confidence = 0.85 if age_hours >= _ANNOUNCE_WINDOW_HOURS else 0.55
        surfaced.append(GapCandidate(
            slug=f"milestone-closed-not-slacked-{milestone.number}",
            headline=f"Milestone #{milestone.number} closed, but no Slack message has ever named it",
            detail=(
                f"'{milestone.title}' (#{milestone.number}) closed "
                f"{milestone.closed_at.isoformat()} ({age_hours:.1f}h ago); "
                "no Slack channel message read so far names it in a 'milestone #N' claim."
            ),
            confidence=confidence,
            evidence=[milestone.url],
        ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    milestones_path: Path | None = None,
    messages_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every prior
    recipe's own `run_recipe_scan` -- `source: "fixture"` is the honest WIP
    marker this recipe carries until the Hand's gateway carries a live
    `ListMilestones`/`SearchChannelMessages` read and these two loaders
    are swapped for real reads. The detection logic does not change when
    that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    milestones = load_milestones(milestones_path)
    messages = load_messages(messages_path)
    surfaced, excluded = compute_gaps(milestones, messages, now=now)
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
