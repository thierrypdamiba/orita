"""The hundred-twenty-fifth real seam recipe, and the twelfth leg of
the dangling-reference family. `RECIPES/dangling-issue-reference/` (task
368) watches this seam inside a commit message; `RECIPES/mention-
dangling-reference/` (task 388) watches it inside a mortal's X mention;
`RECIPES/release-note-dangling-reference/` (task 401) watches it inside a
release body; `RECIPES/issue-body-dangling-reference/` (task 504) watches
it inside an issue or pull request's own OPENING body; `RECIPES/milestone-
body-dangling-reference/` (task 522) watches it inside a milestone's own
description; `RECIPES/own-tweet-dangling-reference/` (task 527) watches it
inside the connected X account's own outbound tweets; `RECIPES/review-
comment-dangling-reference/` (task 534) watches it inside a pull request's
own inline, per-line REVIEW comments; `RECIPES/issue-comment-dangling-
reference/` watches it inside the ordinary issue/PR timeline conversation;
`RECIPES/linear-comment-dangling-reference/` (task 645) watches it inside
a comment left on Linear; `RECIPES/slack-message-dangling-reference/`
watches it inside a message posted to a Slack channel; `RECIPES/notion-
page-dangling-reference/` (ROADMAP.md #2729) watches it inside a Notion
page's own title+body. None of the eleven ever read a file written to
Dropbox.

`RECIPES/dropbox-file-claims-unfixed-issue/`'s own docstring (ROADMAP.md
#2911, the hundred-twenty-first real recipe) named this seam explicitly
as a future recipe's own, not its: "If the issue does not exist at all,
that is a future `dropbox-file-dangling-reference`'s own seam, not this
one's -- excluded here, named not hidden." This recipe is that forward
pointer, made real. It is also the sixth toolkit (after github, x,
slack, linear, notion) to grow a dangling-reference leg of its own,
closing the one gap that stood out structurally: every other non-GitHub
toolkit this engine reads (gmail, google_calendar, slack, linear, notion)
already carries both a `*-claims-*` family AND a plain `*-dangling-
reference` sibling watching the SAME text surface for a bare `#N` with
no closing-keyword/claim-phrase attached; dropbox had grown all four
`dropbox-file-claims-*` siblings but never this one.

Same inbound shape as its eleven dangling-reference siblings: extract
every bare `#N` reference from a Dropbox file's own text (its path +
content, concatenated the same way `dropbox-file-claims-unfixed-issue`
already does) and check it against BOTH the live issue list and the live
PR list -- GitHub shares one number sequence between the two, so checking
only one would misfire on a perfectly good reference to a merged PR, the
exact crying-wolf failure Ogun's law calls fatal.

Reuses `seam_engine.references.referenced_numbers` verbatim -- the one
shared `#N`-extraction grammar all eleven prior dangling-reference
siblings already import from the same place, so a future tightening of
the pattern lands in all twelve detectors at once or not at all, never a
thirteenth independently retyped copy.

Read-only, MOCK ONLY, same as every recipe under CONTRIBUTING.md's law:
this module only ever reads three local fixture files (`files.json`,
`issues.json`, `pulls.json`), shaped like what a real
`SearchFileContent`/`ListIssues`/`ListPullRequests` read would return.
All three scopes already sit cleared on `SCOPES.md`'s oath table --
`SearchFileContent` since `dropbox-file-claims-dangling-milestone`
(ROADMAP.md #2890) first asked the oath for it, `ListIssues`/
`ListPullRequests` since the GitHub row's own founding. No new scope,
no `consent.py`/`SCOPES.md`/issue-template edit required -- unlike
`notion-page-dangling-reference`, which had to ask the oath for a brand
new Notion read scope the same hour it shipped, this recipe's own
toolkit was already fully cleared by its four `claims-*` siblings.
`SCOPES.md`'s existing Dropbox WIP note already covers this recipe too
(zero Dropbox-read tools exposed on the-hand gateway today, per
`tools/arcade_app_watch.py`'s own durable log) -- no new WIP note needed,
same as the recipe that opened this toolkit.

The seam: a bare `#N` reference inside a Dropbox file's own text (its
path or its content) names a GitHub issue or PR number. If no issue or
PR with that number exists in either tracker, whoever wrote the file has
a belief about the project that is already out of sync with GitHub's
real number space -- a typo, a reference to something deleted, or a
number meant for a different repo -- and nothing on either platform ever
compares the two. A file with no `#N` reference at all produces no
candidate whatsoever, not even an excluded one -- the identical "not an
invite at all" exclusion every dangling-reference sibling already makes
for a reference-free source. A cross-repo `owner/repo#N` reference is
never even extracted as a candidate -- that names a different repo's own
number space on purpose. This never grades or blames whoever wrote the
file -- CONTRIBUTING.md's "No grading, ever" law, same as every recipe
in this engine: the headline names the gap between two records, not a
person's error.

Confidence is age-gated by the file's own `last_modified_at`, holding
`dropbox-file-claims-unfixed-issue`'s, `notion-page-dangling-reference`'s,
and every other text-surface sibling's identical 0.85/0.55 edit-grace-
window bar exactly (24 hours) -- not an independently re-reasoned number
just because the seam inside this toolkit is new again. A Dropbox file,
like a Notion page, an ordinary GitHub issue comment, or a Slack message,
is a text surface its owner can still edit at any time, so a reference
caught within the grace window may simply not have been fixed yet,
scoring the lower bar (0.55) rather than the higher one (0.85) a stale,
unedited reference earns.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from seam_engine.references import referenced_numbers as _referenced_numbers
from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
DEFAULT_FILES_FIXTURE = _HERE.parents[1] / "fixtures" / "dropbox_file_dangling_reference" / "files.json"
DEFAULT_ISSUES_FIXTURE = _HERE.parents[1] / "fixtures" / "dropbox_file_dangling_reference" / "issues.json"
DEFAULT_PULLS_FIXTURE = _HERE.parents[1] / "fixtures" / "dropbox_file_dangling_reference" / "pulls.json"

# A dangling reference in a Dropbox file touched less than this many
# hours ago is not yet scored as a confirmed gap -- it may simply not
# have been fixed yet. Same 24-hour shape as dropbox-file-claims-
# unfixed-issue's and notion-page-dangling-reference's own
# _EDIT_GRACE_WINDOW_HOURS, applied here for the identical reason: a
# Dropbox file is a text surface its owner can still edit at any time.
_EDIT_GRACE_WINDOW_HOURS = 24.0


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _load_rows(path: Path) -> list[Any]:
    """Refuses a syntactically valid but non-list payload with a named
    error, the same guard every sibling detector's own `_load_rows` holds
    (task 358/359's fix, applied here from the start)."""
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
    url: str


@dataclass
class PullRequest:
    number: int
    url: str


def load_files(path: Path | None = None) -> list[DropboxFile]:
    rows = _load_rows(path or DEFAULT_FILES_FIXTURE)
    return [
        DropboxFile(
            path=r["path"], owner=r["owner"],
            text=r.get("text") or "",
            last_modified_at=_parse_ts(r["last_modified_at"]), url=r["url"],
        )
        for r in rows
    ]


def load_issues(path: Path | None = None) -> list[Issue]:
    rows = _load_rows(path or DEFAULT_ISSUES_FIXTURE)
    return [Issue(number=r["number"], url=r["url"]) for r in rows]


def load_pulls(path: Path | None = None) -> list[PullRequest]:
    rows = _load_rows(path or DEFAULT_PULLS_FIXTURE)
    return [PullRequest(number=r["number"], url=r["url"]) for r in rows]


def _confidence_for(last_modified_at: datetime, *, now: datetime) -> float:
    age_hours = (now - last_modified_at).total_seconds() / 3600.0
    return 0.85 if age_hours >= _EDIT_GRACE_WINDOW_HOURS else 0.55


def compute_gaps(
    files: list[DropboxFile], issues: list[Issue], pulls: list[PullRequest], *, now: datetime
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every sibling
    detector's own `compute_gaps`. A file with no `#N` reference at all
    (including an empty-text file) is never examined -- it claims nothing
    about a second record, so there is no seam to weigh, the identical
    "not an invite at all" exclusion `notion-page-dangling-reference.
    compute_gaps` already makes for a reference-free page."""
    known_numbers = {i.number for i in issues} | {p.number for p in pulls}

    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    for file in files:
        if not file.text:
            continue

        # dict.fromkeys dedupes, order-preserving: a file naming the same
        # #N twice must not produce two identical GapCandidates that tie
        # each other out of rank()'s SEPARATION_MARGIN (task 442's
        # precedent, held by every sibling in this family).
        for n in dict.fromkeys(_referenced_numbers(file.text)):
            if n in known_numbers:
                excluded.append(GapCandidate(
                    slug=f"dropbox-file-ref-matched-{file.path}-{n}",
                    headline=f"Dropbox file {file.path}'s reference to #{n} matches a real issue or PR",
                    detail=f"'{file.path}' ({file.url}) references #{n}; a real issue or "
                           f"pull request #{n} exists in this repo. No seam here.",
                    confidence=0.0,
                    evidence=[file.url],
                ))
                continue

            surfaced.append(GapCandidate(
                slug=f"dropbox-file-dangling-reference-{file.path}-{n}",
                headline=f"Dropbox file {file.path} references #{n}, but no issue or PR #{n} exists here",
                detail=f"'{file.path}' ({file.url}) references #{n}; ListIssues + "
                       f"ListPullRequests found no issue or pull request with that number "
                       f"in this repo. Whoever wrote this file has a belief about the "
                       f"project that is already out of sync with GitHub's real number "
                       f"space -- a typo, a reference to something deleted, or a number "
                       f"meant for a different repo.",
                confidence=_confidence_for(file.last_modified_at, now=now),
                evidence=[file.url],
            ))

    surfaced.sort(key=lambda g: g.confidence, reverse=True)
    return surfaced, excluded


def run_recipe_scan(
    files_path: Path | None = None,
    issues_path: Path | None = None,
    pulls_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's `entrypoint`. Same output shape as every sibling
    recipe's own `run_recipe_scan` -- `source: "fixture"` is the honest
    WIP marker this recipe carries until the Hand's gateway carries a
    live `SearchFileContent`/`ListIssues`/`ListPullRequests` read for a
    connected Dropbox account and these three loaders are swapped for
    real calls. The detection logic does not change one line when that
    happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    files = load_files(files_path)
    issues = load_issues(issues_path)
    pulls = load_pulls(pulls_path)
    surfaced, excluded = compute_gaps(files, issues, pulls, now=now)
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
