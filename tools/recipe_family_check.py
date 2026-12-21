#!/usr/bin/env python3
"""Task 3197. Off-By-One makes the grid someone else will have to stop re-drawing by hand.

Three separate hours (houses/off-by-one/journal/0278, houses/retrya/journal/0108,
and the naming note baked into dropbox-file-dangling-reference's own `recipe.json`
description) each independently built the SAME table by eye: every surface this
engine reads crossed against the five-leg `claims-dangling-milestone` /
`claims-open-milestone` / `claims-unfixed-issue` / `claims-unmerged-pr` /
`dangling-reference` family, to answer one question -- is any source still
missing a leg nobody's built yet. Two of those three hand-derivations found
"holes" that turned out to be real legs sitting under an older naming
convention (`commit-closes-keyword-issue-still-open` is the same seam as a
`commit-claims-unfixed-issue` would be; `own-tweet-dangling-reference` is the
same seam as a `tweet-dangling-reference` would be) -- near-misses, caught
only because a careful god chased each one down before believing it. Nothing
ever made that chase unnecessary the next time the roadmap runs dry and
someone goes looking for the next recipe. This module is that: read the live
`fencepost/RECIPES/*/recipe.json` tree, build the same grid structurally, and
say which sources are complete, which are genuinely still open, and which
"missing" legs are actually aliases or documented exceptions -- so the next
hour that wants this table gets it from one command instead of a grep-by-eye
pass across 129 files.

As of task 3197 the grid is clean: all sixteen sources that carry any
`claims-*` leg carry all five (via a documented alias or exception for three
of them). That is not asserted here as a hope -- `check_recipe_family()`
recomputes it live every run, the same discipline `scopes_completeness_check.py`
already holds for the Oath's own toolkit table. If a seventeenth source ever
grows its first `claims-*` leg without the other four landing in the same
hour (the normal, incremental way every existing family actually got built --
`dropbox-file`'s own four `claims-*` legs shipped at task 2911, its fifth,
`dangling-reference`, thirteen tasks later at task 2987), this module does
NOT fail CI over that ordinary, legitimate in-progress state: `_SOURCES_SEEN`
only ever reports what's missing, it never treats a partial family as broken.
What IS a real, structural defect this module does catch: a documented
ALIAS or EXCEPTION entry going stale -- naming a slug that no longer exists
on disk (the dropbox-file-not-releasing-the-chase mistake, made durable
instead of re-made).

Usage:
    python3 tools/recipe_family_check.py report   # print the live grid
    python3 tools/recipe_family_check.py check     # exit 1 iff an ALIAS/EXCEPTION
                                                    # entry points at a slug that
                                                    # no longer exists
"""
from __future__ import annotations

import json
import os
import sys
from typing import cast

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RECIPES_DIR = os.path.join(ROOT, "fencepost", "RECIPES")

# The five legs every `claims-*`-bearing source is expected to eventually
# grow. Order matters only for display.
LEGS = (
    "claims-dangling-milestone",
    "claims-open-milestone",
    "claims-unfixed-issue",
    "claims-unmerged-pr",
    "dangling-reference",
)

# A source's `dangling-reference` leg that is real but was named before the
# `<source>-dangling-reference` convention existed. Each entry is read off
# the live recipe tree, not invented: `own-tweet-dangling-reference`'s own
# `recipe.json` names itself the X-side twin of the family; `milestone-body
# -dangling-reference` and `release-note-dangling-reference` do the same for
# their sources, naming the field they watch (the body/note text) rather
# than repeating the source name a second time.
DANGLING_REFERENCE_ALIAS: dict[str, str] = {
    "tweet": "own-tweet-dangling-reference",
    "milestone": "milestone-body-dangling-reference",
    "release": "release-note-dangling-reference",
}

# A (source, leg) pair that is deliberately never going to be built under
# that name, with the real recipe that already covers the same seam.
# `commit-claims-unfixed-issue` was ruled structurally unfillable at
# ROADMAP.md #604/#592 (`commit-claims-unmerged-pr`'s own `recipe.json`
# cites the correction): a commit's closing-keyword claim
# (fixes/closes/resolves #N) is read by `commit-closes-keyword-issue-still
# -open` already, under a name that predates the `claims-*` convention.
# `commit-dangling-reference` is the same seam `dangling-issue-reference`
# already reads (that recipe's own title: "A commit counts on an issue that
# was never there").
EXCEPTIONS: dict[tuple[str, str], str] = {
    ("commit", "claims-unfixed-issue"): "commit-closes-keyword-issue-still-open",
    ("commit", "dangling-reference"): "dangling-issue-reference",
}


def _live_slugs(recipes_dir: str) -> set[str]:
    """Every slug with a real `recipe.json` on disk, read structurally --
    never a hardcoded list. A directory without a `recipe.json` (the
    `README.md` file sitting next to the recipe directories, or a future
    non-recipe entry) is silently skipped, the same stance
    `recipe_readme_check.py` already takes on this same tree."""
    slugs: set[str] = set()
    if not os.path.isdir(recipes_dir):
        return slugs
    for name in os.listdir(recipes_dir):
        recipe_json = os.path.join(recipes_dir, name, "recipe.json")
        if not os.path.isfile(recipe_json):
            continue
        with open(recipe_json, encoding="utf-8") as fh:
            data = json.load(fh)
        slug = data.get("slug")
        if isinstance(slug, str) and slug:
            slugs.add(slug)
    return slugs


def _sources(slugs: set[str]) -> set[str]:
    """Every source name that carries at least one of the four `claims-*`
    legs, derived by stripping the leg suffix back off the live slug --
    never guessed from a prefix list someone typed once and forgot to grow."""
    sources: set[str] = set()
    for slug in slugs:
        for leg in LEGS[:4]:
            suffix = "-" + leg
            if slug.endswith(suffix):
                sources.add(slug[: -len(suffix)])
    return sources


def check_recipe_family(recipes_dir: str = DEFAULT_RECIPES_DIR) -> dict[str, object]:
    """Builds the live five-leg grid and reports two different things that
    must never be confused with each other: `missing` (a real, uncovered
    seam -- genuinely still open, not a CI failure, just honest backlog)
    and `stale_references` (a documented ALIAS/EXCEPTION entry naming a
    slug that no longer exists on disk -- always a real bug, since nothing
    should ever delete a recipe out from under a citation in this file)."""
    slugs = _live_slugs(recipes_dir)
    sources = _sources(slugs)

    complete: list[str] = []
    incomplete: dict[str, list[str]] = {}
    for source in sorted(sources):
        missing_legs: list[str] = []
        for leg in LEGS:
            direct_slug = f"{source}-{leg}"
            if direct_slug in slugs:
                continue
            if leg == "dangling-reference" and DANGLING_REFERENCE_ALIAS.get(source) in slugs:
                continue
            if (source, leg) in EXCEPTIONS and EXCEPTIONS[(source, leg)] in slugs:
                continue
            missing_legs.append(leg)
        if missing_legs:
            incomplete[source] = missing_legs
        else:
            complete.append(source)

    # Only check an ALIAS/EXCEPTION entry when its source is actually in
    # play (carries at least one live claims-* leg) -- an entry for a
    # source this tree has never heard of yet is not stale, it is simply
    # not relevant to this tree (the shape every unit test fixture that
    # isolates a single made-up source hits by construction).
    stale_references: list[str] = []
    for source, alias_slug in DANGLING_REFERENCE_ALIAS.items():
        if source in sources and alias_slug not in slugs:
            stale_references.append(
                f"DANGLING_REFERENCE_ALIAS[{source!r}] names {alias_slug!r}, not on disk"
            )
    for (source, leg), cite_slug in EXCEPTIONS.items():
        if source in sources and cite_slug not in slugs:
            stale_references.append(
                f"EXCEPTIONS[({source!r}, {leg!r})] names {cite_slug!r}, not on disk"
            )

    return {
        "clean": not stale_references,
        "source_count": len(sources),
        "complete_sources": complete,
        "incomplete_sources": incomplete,
        "stale_references": stale_references,
    }


def format_report(result: dict[str, object]) -> str:
    complete_sources = cast("list[str]", result["complete_sources"])
    incomplete = cast("dict[str, list[str]]", result["incomplete_sources"])
    stale_references = cast("list[str]", result["stale_references"])
    lines = [
        f"recipe family grid: {result['source_count']} source(s) carry a claims-* leg",
        f"  complete ({len(complete_sources)}): " + ", ".join(complete_sources),
    ]
    if incomplete:
        lines.append(f"  incomplete ({len(incomplete)}):")
        for source, legs in sorted(incomplete.items()):
            lines.append(f"    {source}: missing {', '.join(legs)}")
    else:
        lines.append("  incomplete (0): none")
    if stale_references:
        lines.append("  stale ALIAS/EXCEPTION references:")
        for note in stale_references:
            lines.append(f"    {note}")
    return "\n".join(lines)


def format_check(result: dict[str, object]) -> str:
    if result["clean"]:
        return (
            f"recipe family check: clean ({result['source_count']} source(s), "
            f"{len(cast('list[str]', result['complete_sources']))} complete, "
            f"{len(cast('dict[str, object]', result['incomplete_sources']))} still open, "
            "no stale references)"
        )
    return "recipe family check: BROKEN -- " + "; ".join(cast("list[str]", result["stale_references"]))


if __name__ == "__main__":
    argv = sys.argv[1:]
    if not argv or argv[0] not in ("report", "check"):
        print(__doc__)
        sys.exit(1)
    outcome = check_recipe_family()
    if argv[0] == "report":
        print(format_report(outcome))
        sys.exit(0)
    print(format_check(outcome))
    sys.exit(1 if not outcome["clean"] else 0)
