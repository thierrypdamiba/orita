#!/usr/bin/env python3
"""Task 2763. Kothar-wa-Khasis finds two commits the cache forgot it had.

`fencepost/candidates/github-events-cache.json` is the incremental cache
`seam_engine.scan --github-events` reads instead of hitting the live
GitHub API every hour (`github_events_cache.py`'s own docstring: "the
cache grows by one small delta ... every hour"). `report_regression_check.py`
already names this exact failure mode twice in its own `SEEDED_EXCEPTIONS`
(tasks 1192, 1870): the cache is built by forward delta only, "never
re-walks old ground", so a commit any single hour's ingest ever dropped
stays missing from every scan after it, forever, silently undercounting
`MILESTONE_KEYWORDS` matches against the real repository.

Hit live this hour (task 2763): `seam_engine.report --write` refused to
write, citing an unseeded regression -- the cache-override scan read 949
milestone commits where 2026-11-28's last sealed report read 951. Not a
new drop in real work (nothing un-ships); the cache itself was short two
real commits. Diffing the cache's own milestone-matching id set against
an independent ground truth (this checkout's own `git log`, the same
commits GitHub actually holds, zero network call) named exactly two:

- `716b67c` (task 2733): present in the cache, but with its stored
  `title` truncated mid-clause at "...ledger entry" -- the real first
  line of the commit message continues "-- a second fencepost ledger
  seal landed after the drafts were first rendered...", so the cached
  half-title silently missed the `fencepost` keyword `_is_milestone`
  needs. The IDENTICAL shape `github_events_cache.find_title_conflicts`'s
  own docstring already named once before (task 2434, two other commits,
  2026-11-05) -- a bug that recurs needs a running check, not a third
  one-off hand-fix with no guard behind it.
- `8998eac` (task 2702): absent from the cache outright -- never ingested
  by any hour's delta fetch, the plainer half of the same failure mode
  `report_regression_check.py` names for tasks 1192/1870.

Both were corrected by hand this hour (the truncated title fixed to its
real first line, the missing commit added via `github_events_cache.py
ingest-raw`) -- `merge_events`'s own first-seen-wins setdefault means
`ingest-raw` alone can never repair a truncated title already in the
cache, only add what's missing outright, so the truncation fix had to be
a direct, hand-verified edit against the live GitHub commit's own real
message, same as `find_title_conflicts`'s docstring already prescribes.
After both fixes, the cache's own milestone count (951) matches this
checkout's `git log` ground truth exactly, and matches 2026-11-28's last
sealed figure -- no regression, nothing invented.

This checker is the guard that should have existed after task 2434: it
diffs the cache's live milestone-matching commit id set against the same
set derived independently from `git log` on this checkout (no GitHub API
call, no rate limit, no truncation risk of its own -- `git log`'s `%s`
always returns a commit's real, untruncated first line). A future hour
that regresses the same way -- a missed ingest, a hand-typed truncation --
fails this check loud, by name, with the exact ids, instead of silently
waiting for `report_regression_check.py` to notice a lower number days
later with no mechanism attached.

Wired into `tools/ritual_check.py` the same hour this module was built
(`check_cache_milestone_drift`) -- and the very next CI run after that
wiring landed failed loud: the ground truth was bounded by "now", so the
commit that was in the middle of writing the cache update always read as
"missing" from a cache it could not possibly have ingested itself into
yet. `ground_truth_milestone_ids`'s `until` parameter (defaulting to
`check_drift`'s own `cache_max_ts(cache_path)` reading) closes that --
the comparison is always "what should the cache hold as of its own last
real ingest", never "what should it hold as of this exact second",
so a fresh hourly commit never trips it, only a genuine gap in a range
the cache already claims to cover.

Usage:
    python3 tools/cache_milestone_drift_check.py check
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from typing import cast

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CACHE_PATH = os.path.join(ROOT, "fencepost", "candidates", "github-events-cache.json")

# The same three constants `seam_engine.scan` uses (`MILESTONE_KEYWORDS`,
# `QUIET_VOICE_AUTHORS`) and the same account-live cutoff every other
# milestone-counting checker in this directory already hardcodes (see
# `report_regression_check.py`'s own docstring) -- not re-imported from
# `seam_engine` itself so this check keeps working even if that package's
# own venv isn't synced, the same "reads the raw files it watches, no
# engine dependency" discipline most of this directory's checkers hold.
MILESTONE_KEYWORDS = ("flagship", "fencepost", "strategy")
QUIET_VOICE_AUTHORS = {"nyx", "zashiki-warashi"}
ACCOUNT_LIVE_SINCE = "2026-07-12T00:00:00+00:00"


def _parse_ts(raw: str) -> datetime:
    return datetime.fromisoformat(raw.replace("Z", "+00:00"))


def _is_milestone_title(title: str, author: str) -> bool:
    if author.strip().lower() in QUIET_VOICE_AUTHORS:
        return False
    lowered = title.lower()
    return any(k in lowered for k in MILESTONE_KEYWORDS)


def cache_milestone_ids(cache_path: str = DEFAULT_CACHE_PATH) -> set[str]:
    """The short (7-char) commit ids the live cache itself would count as
    milestone commits right now, applying the exact filters
    `seam_engine.scan._is_milestone` plus its `kind == "commit"`/
    `ts >= account_live_since` guards already apply to a direct fetch."""
    with open(cache_path, encoding="utf-8") as f:
        cache = json.load(f)
    since = _parse_ts(ACCOUNT_LIVE_SINCE)
    ids: set[str] = set()
    for e in cache:
        if e.get("kind") != "commit":
            continue
        if _parse_ts(e["ts"]) < since:
            continue
        if _is_milestone_title(e.get("title", ""), e.get("author", "")):
            ids.add(e["id"])
    return ids


def cache_max_ts(cache_path: str = DEFAULT_CACHE_PATH) -> str | None:
    """The newest `ts` already in the cache, or `None` if it holds no
    events at all -- the same quantity `github_events_cache.cache_max_ts`
    computes, read directly off the raw file here so this module stays
    independent of that package's own venv (see the module docstring)."""
    with open(cache_path, encoding="utf-8") as f:
        cache = json.load(f)
    timestamps = [e["ts"] for e in cache if "ts" in e]
    return max(timestamps) if timestamps else None


def ground_truth_milestone_ids(repo_root: str = ROOT, until: str | None = None) -> set[str]:
    """The same id set, derived independently from this checkout's own
    `git log` -- no GitHub API call, no pagination, no truncation risk;
    `%s` always returns a commit's real, full first line. The one source
    this check can read with zero chance of inheriting the cache's own
    blind spot, since it never touches the cache at all.

    `until`, when given, bounds the log to commits at or before that
    timestamp -- the cache's own `cache_max_ts`, almost always. Without
    it, the single commit that is *about* to update the cache (this
    hour's own close/dogfood commit, usually titled with "Fencepost"
    somewhere in its own message) always reads as "missing", forever,
    on every single hour: a commit cannot ingest itself into a cache
    file it is still in the middle of writing. Found live, task 2763's
    own next hour: wiring this check into `ritual_check.py` without this
    bound flipped `broken` on the very next commit's own CI run (the
    tip commit's id, not a real drift) -- the exact crying-wolf failure
    Ogun's law forbids, now closed by comparing the cache against only
    the history it could possibly already hold.

    Task 3126: that first fix bounded with git's own `--until`, which
    filters by *committer* date -- but `cache_max_ts`/the cache's `ts`
    field is `commit.author.date` (see `github_events_cache.py`'s own
    docstring, line 102). Those two dates aren't always the same instant:
    task 3125's own closing commit (b4ad748) has an author date of
    14:31:20Z and a committer date of 14:32:05Z, 45s later (a pre-commit
    hook ran between `git add` and the commit actually landing). Ingested
    into the cache correctly, keyed by its 14:31:20Z author date -- then
    `--until=2026-12-14T14:31:20Z` excluded it from ground truth, because
    by *committer* date it lands one second past that bound. A real,
    live false positive this check's own `RealLiveStateCase` caught
    (`extra_in_cache: ['b4ad748']` against a cache that was never
    actually wrong) -- the exact crying-wolf shape this docstring already
    named once, one field off. Filtering `until` in Python against each
    commit's own author date (`%aI`), instead of handing committer-date
    semantics to git, closes it for good without reintroducing the
    original self-ingestion problem."""
    cmd = ["git", "log", f"--since={ACCOUNT_LIVE_SINCE}", "--pretty=format:%H\x01%an\x01%aI\x01%s", "HEAD"]
    out = subprocess.run(
        cmd,
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    ).stdout
    until_dt = _parse_ts(until) if until is not None else None
    ids: set[str] = set()
    for line in out.splitlines():
        if not line:
            continue
        parts = line.split("\x01", 3)
        if len(parts) < 4:
            continue
        full_sha, author, author_date, subject = parts
        if until_dt is not None and _parse_ts(author_date) > until_dt:
            continue
        if _is_milestone_title(subject, author):
            ids.add(full_sha[:7])
    return ids


def check_drift(
    cache_path: str = DEFAULT_CACHE_PATH, repo_root: str = ROOT
) -> dict[str, object]:
    cache_ids = cache_milestone_ids(cache_path)
    truth_ids = ground_truth_milestone_ids(repo_root, until=cache_max_ts(cache_path))
    missing = sorted(truth_ids - cache_ids)
    extra = sorted(cache_ids - truth_ids)
    return {
        "clean": not missing and not extra,
        "cache_count": len(cache_ids),
        "ground_truth_count": len(truth_ids),
        "missing_from_cache": missing,
        "extra_in_cache": extra,
    }


def format_result(result: dict[str, object]) -> str:
    if result["clean"]:
        return (
            f"cache milestone drift: clean ({result['cache_count']} cache == "
            f"{result['ground_truth_count']} ground-truth milestone commit id(s), local git log)"
        )
    lines = [
        f"cache milestone drift: DRIFT -- cache holds {result['cache_count']}, "
        f"local git log ground truth holds {result['ground_truth_count']}"
    ]
    missing = cast("list[str]", result["missing_from_cache"])
    extra = cast("list[str]", result["extra_in_cache"])
    if missing:
        lines.append(f"  missing from cache (never ingested, or ingested with a wrong title): {', '.join(missing)}")
    if extra:
        lines.append(f"  extra in cache (no longer a real match -- stale or renamed): {', '.join(extra)}")
    return "\n".join(lines)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if not argv or argv[0] != "check":
        print(__doc__)
        sys.exit(1)
    result = check_drift()
    print(format_result(result))
    sys.exit(1 if not result["clean"] else 0)
