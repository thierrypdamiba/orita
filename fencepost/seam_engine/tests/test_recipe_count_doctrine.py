"""Task 156. The Wall's own "Three real recipes stand today" line
(`docs/fencepost/index.html`) is a literal cardinal claim about
`discover_recipes()`'s real output -- true today (three real slugs under
RECIPES/), and, like `oracle/SCOPES.md`'s "34 tests" claim before task 153,
structurally unguarded: nothing anywhere cross-checks the site's own word
against the live count `discover_recipes()` actually returns.
`tests/test_fencepost_site_recipes.py::test_names_all_three_real_recipes`
only checks presence -- each of three known slugs appears somewhere in the
page's text -- never cardinality; a fourth merged recipe would still pass
it. `test_recipes.py::test_discover_recipes_finds_all_three_real_recipes`
and `test_recipes_doctrine.py::test_the_real_repo_tree_discovers_cleanly`
both assert `len(...) >= 3` / `>= 1` on purpose, a floor not an exact
count -- CONTRIBUTING.md's whole mechanism exists to invite a fourth
recipe, and the day one merges, the site's "Three real recipes stand
today" goes stale in public with every existing test still green.

This file closes that gap the same way task 153 closed oracle/SCOPES.md's
stale count claim: extract the claimed cardinal word from the live site
text (never a second hand-typed "3"), compute the real count from
`discover_recipes()` against the real repo tree, assert the two agree, and
prove with a real mutation fixture that a genuine fourth recipe would flip
the check red.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from seam_engine.recipes import discover_recipes

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = FENCEPOST_ROOT.parent
SITE_PATH = REPO_ROOT / "docs" / "fencepost" / "index.html"

_CARDINAL_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "twenty-one": 21, "twenty-two": 22, "twenty-three": 23, "twenty-four": 24,
    "twenty-five": 25, "twenty-six": 26, "twenty-seven": 27, "twenty-eight": 28,
    "twenty-nine": 29, "thirty": 30, "thirty-one": 31, "thirty-two": 32,
    "thirty-three": 33, "thirty-four": 34, "thirty-five": 35, "thirty-six": 36,
    "thirty-seven": 37, "thirty-eight": 38, "thirty-nine": 39, "forty": 40,
    "forty-one": 41, "forty-two": 42, "forty-three": 43, "forty-four": 44,
    "forty-five": 45, "forty-six": 46, "forty-seven": 47, "forty-eight": 48,
    "forty-nine": 49, "fifty": 50, "fifty-one": 51, "fifty-two": 52,
    "fifty-three": 53, "fifty-four": 54, "fifty-five": 55, "fifty-six": 56,
    "fifty-seven": 57, "fifty-eight": 58, "fifty-nine": 59, "sixty": 60,
    "sixty-one": 61, "sixty-two": 62, "sixty-three": 63, "sixty-four": 64,
    "sixty-five": 65, "sixty-six": 66, "sixty-seven": 67, "sixty-eight": 68,
    "sixty-nine": 69, "seventy": 70, "seventy-one": 71, "seventy-two": 72,
    "seventy-three": 73, "seventy-four": 74, "seventy-five": 75,
    "seventy-six": 76, "seventy-seven": 77, "seventy-eight": 78,
    "seventy-nine": 79, "eighty": 80, "eighty-one": 81, "eighty-two": 82,
    "eighty-three": 83, "eighty-four": 84, "eighty-five": 85, "eighty-six": 86,
    "eighty-seven": 87, "eighty-eight": 88, "eighty-nine": 89, "ninety": 90,
    "ninety-one": 91, "ninety-two": 92, "ninety-three": 93, "ninety-four": 94,
    "ninety-five": 95, "ninety-six": 96, "ninety-seven": 97, "ninety-eight": 98,
    "ninety-nine": 99, "one hundred": 100, "one hundred one": 101,
    "one hundred two": 102, "one hundred three": 103, "one hundred four": 104,
    "one hundred five": 105, "one hundred six": 106, "one hundred seven": 107,
    "one hundred eight": 108, "one hundred nine": 109, "one hundred ten": 110,
    "one hundred eleven": 111, "one hundred twelve": 112,
    "one hundred thirteen": 113, "one hundred fourteen": 114,
    "one hundred fifteen": 115, "one hundred sixteen": 116,
    "one hundred seventeen": 117, "one hundred eighteen": 118,
    "one hundred nineteen": 119, "one hundred twenty": 120,
    "one hundred twenty-one": 121, "one hundred twenty-two": 122,
    "one hundred twenty-three": 123, "one hundred twenty-four": 124,
    "one hundred twenty-five": 125, "one hundred twenty-six": 126,
    "one hundred twenty-seven": 127, "one hundred twenty-eight": 128,
    "one hundred twenty-nine": 129,
}

# The cardinal word itself may be a single hyphenated token ("ninety-nine")
# or two-to-four separate words ("one hundred", "one hundred one",
# "one hundred twenty-one") -- task 1195's own fix widened this from one
# word to two the first time the claim ever needed a second word; the
# SECOND widening (two to three real words) came the day the count first
# needed a third (email-claims-dangling-milestone, the hundred-first real
# recipe): every count through 99 fits one hyphenated token, 100 is "one
# hundred" (two words), and 101 is "one hundred one" (three words) in
# ordinary English prose. ROADMAP.md #2911 (dropbox-file-claims-unfixed-
# issue, the hundred-twenty-first) is the THIRD widening (three to four):
# "one hundred twenty-one" tokenizes as four word-components once the
# hyphen inside "twenty-one" counts as its own separator ("one", "hundred",
# "twenty", "one") -- the identical shape caught live the same hour in
# `tools/recipe_readme_check.py`'s own `_SECTION_COUNT_CLAIM_RE`, fixed
# here too rather than left for the next recipe to rediscover.
_CLAIM_RE = re.compile(r"([A-Za-z]+(?:[ -][A-Za-z]+){0,3}) real recipes stand today")


def claimed_recipe_count(site_text: str) -> int:
    """Live-extract the site's own cardinal claim -- never a hand-typed 3.
    Raises if the claim sentence is missing, or its cardinal word is one
    this check doesn't recognize, rather than silently passing an
    unchecked claim through."""
    match = _CLAIM_RE.search(site_text)
    if not match:
        raise AssertionError(
            "docs/fencepost/index.html no longer contains a "
            "'<Cardinal> real recipes stand today' sentence -- this "
            "doctrine test has nothing left to cross-check against reality"
        )
    word = match.group(1).lower()
    if word not in _CARDINAL_WORDS:
        raise AssertionError(
            f"docs/fencepost/index.html's recipe-count claim uses an "
            f"unrecognized cardinal word {word!r} -- add it to "
            "_CARDINAL_WORDS before trusting this check"
        )
    return _CARDINAL_WORDS[word]


def real_recipe_count(fencepost_root: Path) -> int:
    return len(discover_recipes(fencepost_root))


def test_claim_extraction_is_structural_not_hardcoded():
    assert claimed_recipe_count("Five real recipes stand today:") == 5
    assert claimed_recipe_count("One real recipes stand today:") == 1


def test_missing_claim_sentence_raises_instead_of_silently_passing():
    with pytest.raises(AssertionError):
        claimed_recipe_count("<p>Nothing here about recipe counts.</p>")


def test_unrecognized_cardinal_word_raises():
    with pytest.raises(AssertionError):
        claimed_recipe_count("Several real recipes stand today:")


def test_real_recipe_count_is_currently_one_hundred_eleven():
    """Regression pin: today's real, live count under RECIPES/. Was 105
    until RECIPES/calendar-event-dangling-reference/ merged (the
    hundred-sixth real recipe), then 106 until RECIPES/repo-description-
    claims-unfixed-issue/ merged (the hundred-seventh), then 107 until
    RECIPES/repo-description-claims-dangling-milestone/ merged (the
    hundred-eighth), then 108 until RECIPES/repo-description-claims-open-
    milestone/ merged (the hundred-ninth), then 109 until RECIPES/repo-
    description-claims-unmerged-pr/ merged (the hundred-tenth), then 110
    until RECIPES/manifest-version-never-tagged/ merged (the
    hundred-eleventh), then 111 until RECIPES/merged-pr-changes-requested-
    not-addressed/ merged (the hundred-twelfth), then 112 until
    RECIPES/readme-star-count-stale/ merged (the hundred-thirteenth), then
    113 until RECIPES/help-wanted-issue-never-referenced/ merged (the
    hundred-fourteenth), then 114 until RECIPES/notion-page-dangling-
    reference/ merged (ROADMAP.md #2729, the hundred-fifteenth), then 115
    until RECIPES/notion-page-claims-unfixed-issue/ merged (ROADMAP.md
    #2731, the hundred-sixteenth), then 116 until RECIPES/notion-page-
    claims-unmerged-pr/ merged (ROADMAP.md #2748, the hundred-seventeenth),
    then 117 until RECIPES/notion-page-claims-dangling-milestone/ merged
    (ROADMAP.md #2750, the hundred-eighteenth), then 118 until
    RECIPES/notion-page-claims-open-milestone/ merged (ROADMAP.md #2751,
    the hundred-nineteenth), then 119 until RECIPES/milestone-closed-not-
    slacked/ merged (ROADMAP.md #2880, the hundred-twentieth), then 120
    until RECIPES/dropbox-file-claims-unfixed-issue/ merged (ROADMAP.md
    #2911, the hundred-twenty-first), then 121/122/123 until dropbox-
    file-claims-unmerged-pr, dropbox-file-claims-dangling-milestone, and
    dropbox-file-claims-open-milestone all merged the same hour (same
    ROADMAP.md #2911), completing the Dropbox toolkit's own claims-*
    grid row in one sitting -- 124, then 125 until RECIPES/dropbox-file-
    dangling-reference/ merged (ROADMAP.md #2987, the hundred-twenty-
    fifth) -- the exact drift this whole doctrine file exists to catch,
    now caught once for real instead of only rehearsed by the mutation
    test below. 126, ROADMAP.md #3027: RECIPES/repo-description-star-
    count-stale/ (retrya), the description-field twin of readme-star-
    count-stale -- the same claim shape, a different unversioned
    surface. 127, ROADMAP.md #3169: RECIPES/tag-ahead-of-manifest-version/
    (ogun), the reverse of manifest-version-never-tagged -- a tag already
    shipped a newer release, but the manifest never caught up. 128,
    ROADMAP.md #3172: RECIPES/merged-pr-not-slacked/ (nisaba), the
    Slack-side twin of merged-pr-not-tweeted -- the PR-granularity leg
    of the "shipped, never announced" family that milestone-closed-not-
    slacked could not see from the milestone level alone. 129, ROADMAP.md
    #3184: RECIPES/issue-closed-not-slacked/ (nisaba), the Slack-side
    twin of issue-closed-not-tweeted -- the issue-granularity leg of the
    same family, completing its Slack side across all three GitHub
    artifact types (milestone, PR, issue) that can close without ever
    being wrapped in each other."""
    assert real_recipe_count(FENCEPOST_ROOT) == 129


def test_site_claim_matches_the_real_live_count():
    site_text = SITE_PATH.read_text(encoding="utf-8")
    assert claimed_recipe_count(site_text) == real_recipe_count(FENCEPOST_ROOT)


def test_one_more_real_recipe_would_flip_this_check_red(tmp_path):
    """Mutation-based hand-verification: reconstruct the real repo's
    RECIPES/ tree plus one synthetic extra recipe, prove `real_recipe_count`
    sees one more than the live baseline, and prove that disagrees with the
    site's real, live claim -- the exact drift this file exists to catch,
    reproduced against real manifests, not asserted on faith.

    Computed against the LIVE baseline (`real_recipe_count(FENCEPOST_ROOT)`),
    never a second hand-typed cardinal -- this is exactly the fix task 156
    itself made to the site's own claim, applied here too, so this test
    does not go stale the next time a real recipe merges (it went stale
    once already: hand-typed as "4" when a real fourth recipe was still
    hypothetical, silently wrong the hour dangling-issue-reference actually
    merged and the live baseline became 4 -- caught before that could ship
    by making the assertion relative, not absolute)."""
    baseline = real_recipe_count(FENCEPOST_ROOT)

    fake_root = tmp_path / "fencepost"
    recipes_dir = fake_root / "RECIPES"
    recipes_dir.mkdir(parents=True)

    real_recipes_dir = FENCEPOST_ROOT / "RECIPES"
    for slug_dir in sorted(p for p in real_recipes_dir.iterdir() if p.is_dir()):
        manifest_src = slug_dir / "recipe.json"
        if not manifest_src.exists():
            continue
        dest = recipes_dir / slug_dir.name
        dest.mkdir()
        (dest / "recipe.json").write_text(
            manifest_src.read_text(encoding="utf-8"), encoding="utf-8"
        )

    extra = recipes_dir / "a-synthetic-extra-recipe"
    extra.mkdir()
    (extra / "recipe.json").write_text(
        json.dumps(
            {
                "slug": "a-synthetic-extra-recipe",
                "title": "A synthetic extra recipe",
                "author": "test",
                "description": "Exists only to prove this doctrine test catches real drift.",
                "toolkit": "github",
                "scopes": ["GetRepository"],
                "fixture": "fixtures/a_synthetic_extra_recipe",
                "detector_file": "detector.py",
                "entrypoint": "run_recipe_scan",
                "confidence_notes": "n/a -- synthetic mutation fixture",
            }
        ),
        encoding="utf-8",
    )

    real_count_with_extra = real_recipe_count(fake_root)
    assert real_count_with_extra == baseline + 1

    site_text = SITE_PATH.read_text(encoding="utf-8")
    assert claimed_recipe_count(site_text) != real_count_with_extra
