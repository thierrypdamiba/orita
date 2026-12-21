"""The hundred-twenty-ninth real seam recipe: a GitHub issue closes -- a
bug fixed, a feature delivered -- but no message in the connected Slack
workspace's own channel history ever names its number.

The Slack-side twin of `issue-closed-not-tweeted` (ROADMAP.md #398, the
twenty-first real recipe): that recipe watches a GitHub issue close with
no tweet from the connected X account ever naming it. `milestone-closed-
not-slacked` (ROADMAP.md #2880, the hundred-twentieth) and `merged-pr-
not-slacked` (ROADMAP.md #3172, the hundred-twenty-eighth) already
brought the identical "GitHub shipped, Slack stayed silent" shape to a
milestone's own close and a PR's own merge; an issue is the one GitHub
artifact type in that family that had not yet gotten its Slack leg, even
though closing one -- a bug fixed, a feature delivered -- is its own
real, user-facing event with no second record it has to acquire before
it becomes announceable, the same argument `issue-closed-not-tweeted`'s
own docstring already made for X.

GitHub+Slack, the same cross-toolkit shape `milestone-closed-not-slacked`
established first. Both scopes already sit on `SCOPES.md`'s cleared oath
table under their own toolkit rows (`ListIssues` from nearly every recipe
in this engine; `SearchChannelMessages` from `slack-message-claims-
unfixed-issue`, the first recipe to clear it) -- no new scope wiring
anywhere in this recipe.

Matching is by exact issue-number substring (`#<N>`), digit-boundary
guarded on both sides via the shared `seam_engine.mention_number.
number_mentioned` -- imported, not retyped, the same reuse discipline
`merged-pr-not-slacked`'s own docstring names explicitly after landing
one hour after a sibling recipe broke CI by retyping this exact pattern.
`#4303` must not be considered mentioned by a Slack message naming the
unrelated, longer `#43023` just because "4303" is a substring of it --
`number_mentioned` already guards this on both sides.

An issue that is still open is not in scope at all -- there is nothing
shipped yet to announce, the same exclusion every sibling in this family
draws at its own front door.

Confidence is age-gated, matching every sibling in this family exactly
(no reason to weigh an issue differently than a milestone or a PR closing
-- the same 24-hour "may simply not have posted yet" grace window
applies): a close with no matching Slack message within
`_ANNOUNCE_WINDOW_HOURS` is not yet a gap; past the window with still no
match, it is.

Read-only, MOCK ONLY, same as every recipe under CONTRIBUTING.md's law:
this module only ever reads two local fixture files (`issues.json`,
`messages.json`), shaped like what a real `ListIssues`/
`SearchChannelMessages` read would return. The detection logic does not
change the day either loader is swapped for a real Arcade read -- the
same boundary `gmail_calendar.py` already holds.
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
_FIXTURE_DIR = _HERE.parents[1] / "fixtures" / "issue_closed_not_slacked"
DEFAULT_ISSUES_FIXTURE = _FIXTURE_DIR / "issues.json"
DEFAULT_MESSAGES_FIXTURE = _FIXTURE_DIR / "messages.json"

# Holds issue-closed-not-tweeted's own 24-hour announce window exactly --
# a Slack channel message is exactly as durable and readable-later as a
# tweet once posted, the same reasoning milestone-closed-not-slacked's own
# module docstring already gives for holding its X-side twin's bar, no
# independently re-derived number.
_ANNOUNCE_WINDOW_HOURS = 24.0


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class ClosedIssue:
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


def load_closed_issues(path: Path | None = None) -> list[ClosedIssue]:
    """Only rows whose `state` reads `closed` (with a real `closed_at`)
    become candidates at all -- an open issue has nothing shipped yet to
    announce, the same front-door exclusion every closed-issue recipe
    before this one draws."""
    rows = _load_rows(path or DEFAULT_ISSUES_FIXTURE)
    return [
        ClosedIssue(
            number=r["number"], title=r["title"], state=r["state"],
            closed_at=_parse_ts(r["closed_at"]) if r.get("closed_at") else None,
            url=r["url"],
        )
        for r in rows
        if r.get("state") == "closed" and r.get("closed_at")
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
    # Digit-boundary match on both sides via the shared seam_engine.
    # mention_number grammar -- see this module's own docstring for why
    # that matters (#4303 must not be satisfied by the unrelated, longer
    # #43023).
    for message in messages:
        if number_mentioned(message.text, number):
            return message
    return None


def compute_gaps(
    issues: list[ClosedIssue], messages: list[SlackMessage], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape every recipe in this
    family returns. A closed issue is excluded, named not hidden, the
    moment a Slack message's text names its number; everything left over
    (never mentioned) is surfaced, aged into a confidence score `rank()`
    can honestly weigh."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for issue in issues:
        message = _find_announcing_message(issue.number, messages)
        if message is not None:
            excluded.append(GapCandidate(
                slug=f"issue-slacked-{issue.number}",
                headline=f"#{issue.number} was named in Slack",
                detail=f"'{issue.title}' (#{issue.number}) is named in {message.url}. No seam here.",
                confidence=0.0,
                evidence=[issue.url, message.url],
            ))
            continue

        if issue.closed_at is None:
            raise ValueError(
                f"compute_gaps(): issue #{issue.number} reached the surfaced-gap "
                "branch with no closed_at -- load_closed_issues() should have "
                "filtered it out before this call."
            )
        age_hours = (now - issue.closed_at).total_seconds() / 3600.0
        confidence = 0.85 if age_hours >= _ANNOUNCE_WINDOW_HOURS else 0.55
        surfaced.append(GapCandidate(
            slug=f"issue-closed-not-slacked-{issue.number}",
            headline=f"#{issue.number} closed, but no Slack message has ever named it",
            detail=(
                f"'{issue.title}' (#{issue.number}) closed {issue.closed_at.isoformat()} "
                f"({age_hours:.1f}h ago); no Slack channel message read so far names it."
            ),
            confidence=confidence,
            evidence=[issue.url],
        ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    issues_path: Path | None = None,
    messages_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every recipe in
    this family -- `source: "fixture"` is the honest WIP marker this
    recipe carries until the Hand's gateway carries a live
    `ListIssues`/`SearchChannelMessages` read wired into the real daily
    run and these two loaders are swapped for real reads. The detection
    logic does not change when that happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    issues = load_closed_issues(issues_path)
    messages = load_messages(messages_path)
    surfaced, excluded = compute_gaps(issues, messages, now=now)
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
