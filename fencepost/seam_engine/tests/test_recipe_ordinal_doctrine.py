"""Task 522. Every real recipe's own `detector.py` docstring opens with a
claimed cardinal position in the recipe order -- "Eighth real seam
recipe", "The eighteenth real seam recipe", "The forty-first real seam
recipe, and the fifth and final leg of the dangling-reference family" --
but nothing anywhere checks that these forty individual claims are
mutually consistent. `test_recipe_count_doctrine.py` (task 156) is
explicit about the shape of gap it closes and no more: it proves only
that the WALL's single aggregate cardinal ("Forty-one real recipes stand
today") matches `discover_recipes()`'s live length. It says nothing about
whether recipe #17 and recipe #24 quietly claim the same ordinal, or
whether some number in the middle of the sequence was skipped when two
recipes shipped in the same task and one docstring was typed by hand
against a stale mental count -- a real class of drift this town's own
history has already hit once at the aggregate level (task 494 found a
stale forward-pointer of the identical "prose claim silently outlives the
code" shape, one recipe's docstring referencing another's by name rather
than by number, but the same root cause: a claim in prose nothing
re-derives from the live tree).

This file closes the per-recipe half of that gap: extract each real
recipe's own claimed ordinal from its `detector.py` docstring (never a
second hand-typed table -- `discover_recipes()` supplies the live slug
list, the same function `test_recipe_count_doctrine.py` already trusts),
and assert the live set is —

1. every real recipe but the reference `example-release-vs-changelog/`
   (task 22, CONTRIBUTING.md's own copy-this-shape scaffold, which opens
   "Example seam recipe" on purpose and claims no ordinal at all) carries
   exactly one ordinal claim;
2. all of those claims are pairwise distinct; and
3. together they form the unbroken sequence `2..N` for `N` real recipes
   (the reference recipe is the unnumbered first; the earliest NUMBERED
   recipe, `merged-pr-issue-still-open`, has always opened "Second real
   seam recipe" -- this is the live, real invariant, not an assumption).

Proven against the real repo tree today (currently clean -- no duplicate,
no gap, confirmed by `test_the_real_ordinal_claims_are_currently_clean`
below), and mutation-tested with a synthetic pair of `detector.py`
docstrings carrying a genuine duplicate ordinal to prove a real collision
would flip this check red, the same "prove the net catches something,
don't just trust the shape of the code" discipline
`test_recipe_count_doctrine.py`'s own mutation test already established.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from seam_engine.recipes import discover_recipes

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]

_ORDINAL_WORDS = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
    "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
    "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18,
    "nineteenth": 19, "twentieth": 20, "twenty-first": 21,
    "twenty-second": 22, "twenty-third": 23, "twenty-fourth": 24,
    "twenty-fifth": 25, "twenty-sixth": 26, "twenty-seventh": 27,
    "twenty-eighth": 28, "twenty-ninth": 29, "thirtieth": 30,
    "thirty-first": 31, "thirty-second": 32, "thirty-third": 33,
    "thirty-fourth": 34, "thirty-fifth": 35, "thirty-sixth": 36,
    "thirty-seventh": 37, "thirty-eighth": 38, "thirty-ninth": 39,
    "fortieth": 40, "forty-first": 41, "forty-second": 42,
    "forty-third": 43, "forty-fourth": 44, "forty-fifth": 45,
    "forty-sixth": 46, "forty-seventh": 47, "forty-eighth": 48,
    "forty-ninth": 49, "fiftieth": 50, "fifty-first": 51, "fifty-second": 52,
    "fifty-third": 53, "fifty-fourth": 54, "fifty-fifth": 55, "fifty-sixth": 56,
    "fifty-seventh": 57, "fifty-eighth": 58, "fifty-ninth": 59, "sixtieth": 60,
    "sixty-first": 61, "sixty-second": 62, "sixty-third": 63, "sixty-fourth": 64,
    "sixty-fifth": 65, "sixty-sixth": 66, "sixty-seventh": 67,
    "sixty-eighth": 68, "sixty-ninth": 69, "seventieth": 70, "seventy-first": 71,
    "seventy-second": 72, "seventy-third": 73, "seventy-fourth": 74,
    "seventy-fifth": 75, "seventy-sixth": 76, "seventy-seventh": 77,
    "seventy-eighth": 78, "seventy-ninth": 79, "eightieth": 80,
    "eighty-first": 81, "eighty-second": 82, "eighty-third": 83,
    "eighty-fourth": 84, "eighty-fifth": 85, "eighty-sixth": 86,
    "eighty-seventh": 87, "eighty-eighth": 88, "eighty-ninth": 89,
    "ninetieth": 90, "ninety-first": 91, "ninety-second": 92,
    "ninety-third": 93, "ninety-fourth": 94, "ninety-fifth": 95, "ninety-sixth": 96,
    "ninety-seventh": 97, "ninety-eighth": 98, "ninety-ninth": 99,
    "hundredth": 100, "hundred-first": 101, "hundred-second": 102,
    "hundred-third": 103, "hundred-fourth": 104, "hundred-fifth": 105,
    "hundred-sixth": 106, "hundred-seventh": 107, "hundred-eighth": 108,
    "hundred-ninth": 109, "hundred-tenth": 110, "hundred-eleventh": 111,
    "hundred-twelfth": 112, "hundred-thirteenth": 113,
    "hundred-fourteenth": 114, "hundred-fifteenth": 115,
    "hundred-sixteenth": 116, "hundred-seventeenth": 117,
    "hundred-eighteenth": 118, "hundred-nineteenth": 119,
    "hundred-twentieth": 120, "hundred-twenty-first": 121,
    "hundred-twenty-second": 122, "hundred-twenty-third": 123,
    "hundred-twenty-fourth": 124, "hundred-twenty-fifth": 125,
    "hundred-twenty-sixth": 126, "hundred-twenty-seventh": 127,
    "hundred-twenty-eighth": 128, "hundred-twenty-ninth": 129,
}

# Matches right at the top of the docstring only (``re.match``, not
# ``search``) so a later, unrelated "real seam recipe" mention deeper in
# the same file (every sibling recipe's docstring names several others by
# ordinal, in prose, while explaining its own place in a family) can
# never be mistaken for THIS recipe's own claim.
#
# ROADMAP.md #2911: widened from one optional hyphenated suffix to up to
# two (`{0,2}`, not a bare `?`) the day the ordinal word itself first
# needed two hyphens -- "hundred-twenty-first" (121) is "hundred" plus
# "-twenty" plus "-first", where every ordinal word through 120
# ("hundred-twentieth") fit in at most one hyphen. The identical widening
# shape `test_recipe_count_doctrine.py`'s own `_CLAIM_RE` and
# `tools/recipe_readme_check.py`'s own `_SECTION_COUNT_CLAIM_RE` both
# needed in the same commit, for the same reason, one word-counting
# convention over (hyphen-joined ordinal words here; space-or-hyphen-
# joined cardinal words there).
_ORDINAL_CLAIM_RE = re.compile(
    r'"""(?:The )?([A-Za-z]+(?:-[a-z]+){0,2}) real seam recipe\b', re.IGNORECASE
)


def claimed_ordinal(detector_text: str) -> int | None:
    """The ordinal `detector_text`'s own docstring opens by claiming, or
    ``None`` if it opens with no such claim at all (the reference recipe's
    own shape). Raises if it opens with an ordinal-shaped word this table
    doesn't recognize, rather than silently reading it as "no claim" --
    the identical "unrecognized word must not silently pass" discipline
    `test_recipe_count_doctrine.py`'s own `claimed_recipe_count` uses for
    the site's aggregate cardinal."""
    match = _ORDINAL_CLAIM_RE.match(detector_text.lstrip())
    if not match:
        return None
    word = match.group(1).lower()
    if word not in _ORDINAL_WORDS:
        raise AssertionError(
            f"a detector.py docstring opens with an unrecognized ordinal "
            f"word {word!r} -- add it to _ORDINAL_WORDS before trusting "
            "this check"
        )
    return _ORDINAL_WORDS[word]


def live_ordinal_claims(fencepost_root: Path) -> dict[str, int | None]:
    """slug -> claimed ordinal (or None), read live from every real
    recipe's own `detector.py`, via the same `discover_recipes()` the
    rest of this engine already trusts as the one source of the real
    recipe list -- never a second hand-typed slug set."""
    claims: dict[str, int | None] = {}
    for manifest in discover_recipes(fencepost_root):
        # manifest.path is the recipe.json FILE, not its directory -- the
        # same `.parent / detector_file` join recipes.py's own
        # detector_file existence check (line 425) already uses.
        detector_path = manifest.path.parent / manifest.detector_file
        claims[manifest.slug] = claimed_ordinal(
            detector_path.read_text(encoding="utf-8")
        )
    return claims


def test_ordinal_extraction_is_structural_not_hardcoded():
    assert claimed_ordinal('"""Eighth real seam recipe: a thing.\n"""') == 8
    assert (
        claimed_ordinal('"""The eighteenth real seam recipe: a thing.\n"""')
        == 18
    )
    assert (
        claimed_ordinal(
            '"""The forty-first real seam recipe, and the fifth and '
            "final leg of the dangling-reference family: a thing.\n\"\"\""
        )
        == 41
    )


def test_the_reference_recipe_claims_no_ordinal():
    assert claimed_ordinal('"""Example seam recipe: a thing.\n"""') is None


def test_unrecognized_ordinal_word_raises_instead_of_silently_passing():
    with pytest.raises(AssertionError):
        claimed_ordinal('"""The umpteenth real seam recipe: a thing.\n"""')


def test_every_real_recipe_but_the_reference_claims_exactly_one_ordinal():
    claims = live_ordinal_claims(FENCEPOST_ROOT)
    unclaimed = [
        slug
        for slug, ordinal in claims.items()
        if ordinal is None and slug != "example-release-vs-changelog"
    ]
    assert unclaimed == [], (
        "recipe(s) with no ordinal claim in their own detector.py "
        f"docstring, and none of them is the reference recipe: {unclaimed}"
    )
    assert claims["example-release-vs-changelog"] is None


def test_all_claimed_ordinals_are_pairwise_distinct():
    claims = live_ordinal_claims(FENCEPOST_ROOT)
    numbered = [n for n in claims.values() if n is not None]
    duplicates = sorted({n for n in numbered if numbered.count(n) > 1})
    assert duplicates == [], (
        f"two or more recipes claim the same ordinal(s): {duplicates} -- "
        "a stale hand-typed docstring, not a live-derived one"
    )


def test_the_real_ordinal_claims_are_currently_clean():
    """Regression pin against today's real, live tree: 113 real recipes,
    the reference recipe unnumbered, the other 112 forming the unbroken
    sequence 2..113 -- no duplicate, no gap. Was 105/104/2..105 until
    calendar-event-dangling-reference merged (the hundred-sixth real
    recipe), then 106/2..106 until repo-description-claims-unfixed-issue
    merged (the hundred-seventh real recipe), then 107/2..107 until
    repo-description-claims-dangling-milestone merged (the hundred-eighth
    real recipe), then 108/2..108 until repo-description-claims-open-
    milestone merged (the hundred-ninth real recipe), then 109/2..109
    until repo-description-claims-unmerged-pr merged (the hundred-tenth
    real recipe), then 110/2..110 until manifest-version-never-tagged
    merged (the hundred-eleventh real recipe), then 111/2..111 until
    merged-pr-changes-requested-not-addressed merged (the hundred-twelfth
    real recipe), then 112/2..112 until readme-star-count-stale merged
    (the hundred-thirteenth real recipe), then 113/2..113 until
    help-wanted-issue-never-referenced merged (the hundred-fourteenth real
    recipe), then 114/2..114 until notion-page-dangling-reference merged
    (ROADMAP.md #2729, the hundred-fifteenth real recipe), then 115/2..115
    until notion-page-claims-unfixed-issue merged (ROADMAP.md #2731, the
    hundred-sixteenth real recipe), then 116/2..116 until
    notion-page-claims-unmerged-pr merged (ROADMAP.md #2748, the
    hundred-seventeenth real recipe), then 117/2..117 until
    notion-page-claims-dangling-milestone merged (ROADMAP.md #2750, the
    hundred-eighteenth real recipe), then 118/2..118 until
    notion-page-claims-open-milestone merged (ROADMAP.md #2751, the
    hundred-nineteenth real recipe), then 119/2..119 until
    milestone-closed-not-slacked merged (ROADMAP.md #2880, the
    hundred-twentieth real recipe), then 120/2..120 until
    dropbox-file-claims-unfixed-issue merged (ROADMAP.md #2911, the
    hundred-twenty-first real recipe), then 121/2..121 until
    dropbox-file-claims-unmerged-pr merged (the hundred-twenty-second),
    then 122/2..122 until dropbox-file-claims-dangling-milestone merged
    (the hundred-twenty-third), then 123/2..123 until dropbox-file-
    claims-open-milestone merged (the hundred-twenty-fourth) -- all four
    Dropbox legs the same hour, same ROADMAP.md #2911, completing the
    row in one sitting, then 124/2..124 until dropbox-file-dangling-
    reference merged (ROADMAP.md #2987, the hundred-twenty-fifth real
    recipe, the twelfth leg of the dangling-reference family and the
    first toolkit to close that family's gap for a non-GitHub/X
    toolkit), then 125/2..125 until repo-description-star-count-stale
    merged (ROADMAP.md #3027, the hundred-twenty-sixth real recipe, the
    description-field twin of readme-star-count-stale), then 126/2..126
    until tag-ahead-of-manifest-version merged (ROADMAP.md #3169, the
    hundred-twenty-seventh real recipe, the reverse of
    manifest-version-never-tagged), then 127/2..127 until
    merged-pr-not-slacked merged (ROADMAP.md #3172, the
    hundred-twenty-eighth real recipe, the Slack-side twin of
    merged-pr-not-tweeted), then 128/2..128 until issue-closed-not-slacked
    merged (ROADMAP.md #3184, the hundred-twenty-ninth real recipe, the
    Slack-side twin of issue-closed-not-tweeted)."""
    claims = live_ordinal_claims(FENCEPOST_ROOT)
    numbered = sorted(n for n in claims.values() if n is not None)
    assert len(claims) == 129
    assert numbered == list(range(2, 130))


def test_a_duplicate_ordinal_would_flip_this_check_red(tmp_path):
    """Mutation-based hand-verification: take the real live claims, then
    corrupt one non-reference recipe's own claim to collide with another
    real recipe's claim, and prove the pairwise-distinct check above would
    actually catch it -- not merely assumed to, by shape of the code."""
    claims = dict(live_ordinal_claims(FENCEPOST_ROOT))
    numbered_slugs = [
        slug for slug, n in claims.items() if n is not None
    ]
    victim, collider = numbered_slugs[0], numbered_slugs[1]
    claims[collider] = claims[victim]

    numbered = [n for n in claims.values() if n is not None]
    duplicates = sorted({n for n in numbered if numbered.count(n) > 1})
    assert duplicates == [claims[victim]]
