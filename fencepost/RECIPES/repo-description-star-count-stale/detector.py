"""The hundred-twenty-sixth real seam recipe: the repository's own
``GetRepository`` description -- a second hand-typed prose surface, read
live every scan, never revisited by anyone once it's written -- can carry
the identical hardcoded "900 stars" claim ``RECIPES/readme-star-count-
stale/`` (task 1647) already watches for inside README.md text. Nothing
had ever checked the description field itself.

Read-only in spirit, MOCK ONLY in practice, same as every recipe before
this one: this module only ever reads two local fixture files
(``repo.json``, ``stargazers.json``), shaped like what ``GetRepository``
(the repo's own ``description`` field) and ``CountStargazers`` would
actually return. Neither scope is new -- both already sit on
``SCOPES.md``'s cleared oath table and ``consent.REQUIRED_SCOPES
["github"]`` before this recipe; nothing new is asked of the gateway.

Distinct from its closest sibling, ``../readme-star-count-stale/``: that
recipe reads README.md (and any other repo FILE) text for a hand-typed
star claim. This recipe reads a different surface entirely -- the one-line
``description`` metadata field GitHub renders at the top of every repo
page and in every search result, which a human types once in a settings
form, not in a committed file, and which nothing on either platform ever
comes back to update either. A repo can keep its README's star claim
perfectly current while its own description field, edited on a different
day in a different place, drifts independently -- two entirely separate
gaps, on two entirely separate surfaces, neither implying the other.

Detection logic (the regex, the at-least-claim ``+`` handling, the
``max(25, 5%)`` staleness floor) is deliberately identical to
``readme-star-count-stale``'s own ``compute_gaps`` -- the seam is the same
shape, only the source surface differs, so there is no reason to invent a
second, slightly-different threshold discipline for the same claim type.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from seam_engine.scan import GapCandidate

_HERE = Path(__file__).resolve().parent
DEFAULT_REPO_FIXTURE = _HERE.parents[1] / "fixtures" / "repo_description_star_count_stale" / "repo.json"
DEFAULT_STARGAZERS_FIXTURE = _HERE.parents[1] / "fixtures" / "repo_description_star_count_stale" / "stargazers.json"

# Identical to readme-star-count-stale's own `_STAR_CLAIM_RE` -- the claim
# shape a human types by hand ("900 stars", "900+ stars", "⭐ 900 GitHub
# stars", "900 ⭐") does not change because the surface it's typed into did.
_STAR_CLAIM_RE = re.compile(
    r"(?:⭐️?\s*)?(\d[\d,]*)(\+?)\s*(?:⭐️?\s*)?(?:GitHub\s+)?stars?\b",
    re.IGNORECASE,
)


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _parse_int(digits: str) -> int:
    return int(digits.replace(",", ""))


@dataclass
class RepoDescription:
    full_name: str
    description: str
    url: str


@dataclass
class StarCount:
    count: int
    checked_at: datetime
    url: str


def load_repo(path: Path | None = None) -> RepoDescription:
    """Read-only: load the repo-shaped row from the fixture (or a real
    ``GetRepository`` read of the same shape, once this recipe's scopes
    graduate off the fixture)."""
    raw = json.loads(Path(path or DEFAULT_REPO_FIXTURE).read_text())
    return RepoDescription(full_name=raw["full_name"], description=raw["description"], url=raw["url"])


def load_star_count(path: Path | None = None) -> StarCount:
    raw = json.loads(Path(path or DEFAULT_STARGAZERS_FIXTURE).read_text())
    return StarCount(count=raw["count"], checked_at=_parse_ts(raw["checked_at"]), url=raw["url"])


def _staleness_threshold(claimed: int) -> int:
    """Identical floor to readme-star-count-stale's own: 25 stars flat, or
    5% of the claimed number, whichever is larger -- never a one- or
    two-star clock-skew flag."""
    return max(25, round(claimed * 0.05))


def compute_gaps(
    repo: RepoDescription, star_count: StarCount
) -> tuple[list[GapCandidate], list[GapCandidate]]:
    """Return (surfaced, excluded) -- same shape as every prior recipe's
    ``compute_gaps``. A repo description with no star claim at all names
    nothing to compare, excluded outright."""
    surfaced: list[GapCandidate] = []
    excluded: list[GapCandidate] = []

    match = _STAR_CLAIM_RE.search(repo.description)
    if not match:
        excluded.append(GapCandidate(
            slug=f"repo-description-no-star-claim-{repo.full_name}",
            headline=f"'{repo.full_name}' description makes no hardcoded star-count claim -- not a gap",
            detail=f"{repo.full_name}'s own description carries no prose sentence naming a star count. Nothing to compare.",
            confidence=0.0,
            evidence=[repo.url],
        ))
        return surfaced, excluded

    claimed = _parse_int(match.group(1))
    is_at_least = match.group(2) == "+"
    threshold = _staleness_threshold(claimed)

    if star_count.count <= claimed:
        excluded.append(GapCandidate(
            slug=f"repo-description-star-claim-current-{repo.full_name}",
            headline=f"'{repo.full_name}' description claims {claimed}{'+' if is_at_least else ''} stars, live count is {star_count.count} -- still true",
            detail=(
                f"{repo.full_name}'s description claims {claimed}{'+' if is_at_least else ''} "
                f"stars; the live count ({star_count.count}) has not moved meaningfully past it."
            ),
            confidence=0.0,
            evidence=[repo.url, star_count.url],
        ))
        return surfaced, excluded

    drift = star_count.count - claimed
    if drift < threshold:
        excluded.append(GapCandidate(
            slug=f"repo-description-star-claim-within-tolerance-{repo.full_name}",
            headline=f"'{repo.full_name}' description claims {claimed}{'+' if is_at_least else ''} stars, live count is {star_count.count} -- drift under the noise floor",
            detail=(
                f"{repo.full_name}'s description claims {claimed}{'+' if is_at_least else ''} "
                f"stars; live count {star_count.count} is only {drift} above it, under this "
                f"recipe's own {threshold}-star staleness floor."
            ),
            confidence=0.0,
            evidence=[repo.url, star_count.url],
        ))
        return surfaced, excluded

    surfaced.append(GapCandidate(
        slug=f"repo-description-star-count-stale-{repo.full_name}",
        headline=f"'{repo.full_name}' description still says {claimed}{'+' if is_at_least else ''} stars -- live count is {star_count.count}",
        detail=(
            f"{repo.full_name}'s own GitHub description claims {claimed}{'+' if is_at_least else ''} "
            f"stars in prose; the live count is now {star_count.count}, {drift} past the claim. "
            "Nothing on either platform ever flags a hand-typed description as it goes stale."
        ),
        confidence=0.7,
        evidence=[repo.url, star_count.url],
    ))
    return surfaced, excluded


def run_recipe_scan(
    repo_path: Path | None = None,
    stargazers_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The manifest's ``entrypoint``. Same output shape as every prior
    recipe's ``run_recipe_scan`` -- ``source: "fixture"`` is the honest WIP
    marker this recipe carries until the Hand's gateway carries a live
    ``GetRepository``/``CountStargazers`` read and these two loaders are
    swapped for real reads. The detection logic does not change when that
    happens."""
    from seam_engine.ranking import rank

    now = now or datetime.now(timezone.utc)
    repo = load_repo(repo_path)
    star_count = load_star_count(stargazers_path)
    surfaced, excluded = compute_gaps(repo, star_count)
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
