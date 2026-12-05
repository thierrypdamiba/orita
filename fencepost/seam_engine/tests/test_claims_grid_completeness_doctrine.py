"""Task 2752. Nine hours of work (ROADMAP #2729-#2751) built the claims-*
grid cell by cell -- each row's own commit message named which "leg" or
"family" it filled, by hand, against its own memory of what came before.
`test_recipe_count_doctrine.py` pins the live recipe COUNT against the
site's cardinal claim, and `test_recipe_ordinal_doctrine.py` pins each
recipe's own ordinal, but nothing anywhere pins the grid's actual SHAPE:
which (source, target) cells exist. A recipe deleted by accident, or a
future recipe merged under a typo'd slug (`-claims-dangling_milestone`,
say), would still leave `discover_recipes()`'s count and every ordinal
correct -- the grid would have a silent hole, or a silent duplicate name
living outside it unnoticed, and nothing here would catch it.

This file closes that gap the same way the other doctrine files do:
derive the grid's own shape from the live `RECIPES/` tree -- never a
second hand-typed source/target list -- and assert the full source x
target product is covered except for exactly one documented, deliberate
exception: `commit-claims-unfixed-issue`. `RECIPES/commit-claims-
unmerged-pr/README.md` (task 604's own correction, re-litigated and
confirmed) already explains why that cell stays empty on purpose --
GitHub's real closing-keyword grammar (`fixes/closes/resolves #N`) is
already `commit-closes-keyword-issue-still-open`'s own seam; a second
recipe watching the identical phrase on the identical surface would be a
pure duplicate, not a gap. Naming the exception here, structurally,
means a future recipe that actually fills it (if the house ever decides
the duplicate framing was wrong) un-breaks this test by deletion, not by
a wider grandfather clause -- and any OTHER cell going missing, for any
reason, still fails loud.
"""
from __future__ import annotations

import re
from pathlib import Path

FENCEPOST_ROOT = Path(__file__).resolve().parents[2]
RECIPES_DIR = FENCEPOST_ROOT / "RECIPES"

# The four claims-targets are a closed, named set across every source's
# own README prose (dangling-milestone, open-milestone, unfixed-issue,
# unmerged-pr) -- unlike sources, which keep growing, no new target has
# been named since the family started. Still derived below from the live
# tree's own suffixes, not trusted blind: a fifth target appearing in the
# live tree and not in this tuple fails loud in
# `test_no_real_cell_sits_outside_the_known_target_set` rather than being
# silently invisible to the rest of this file's own product check.
_KNOWN_TARGETS = ("dangling-milestone", "open-milestone", "unfixed-issue", "unmerged-pr")

# The one documented, deliberate exception -- not a gap. See this file's
# own module docstring and RECIPES/commit-claims-unmerged-pr/README.md.
_DOCUMENTED_EXCEPTIONS = frozenset({("commit", "unfixed-issue")})

_CELL_RE = re.compile(
    r"^(?P<source>[a-z0-9]+(?:-[a-z0-9]+)*)-claims-(?P<target>" + "|".join(_KNOWN_TARGETS) + r")$"
)


def _live_slugs() -> list[str]:
    return sorted(p.name for p in RECIPES_DIR.iterdir() if p.is_dir())


def _live_grid_cells(slugs: list[str]) -> set[tuple[str, str]]:
    """Every real `<source>-claims-<target>` slug in the live tree, split
    into its (source, target) pair. A slug that merely CONTAINS "-claims-"
    but doesn't end in one of the four known targets (there are none
    today) is deliberately excluded here and caught by
    `test_no_real_cell_sits_outside_the_known_target_set` instead, so this
    function's own output never silently drops a real cell."""
    cells = set()
    for slug in slugs:
        match = _CELL_RE.match(slug)
        if match:
            cells.add((match.group("source"), match.group("target")))
    return cells


def _live_sources(cells: set[tuple[str, str]]) -> set[str]:
    return {source for source, _ in cells}


def test_no_real_cell_sits_outside_the_known_target_set():
    """Every slug containing "-claims-" ends in one of the four known
    targets. If this ever fails, a fifth target has been born and
    `_KNOWN_TARGETS` (and this file's whole product check) needs it added
    by hand before the rest of this file can be trusted again."""
    slugs = _live_slugs()
    unmatched = [
        slug for slug in slugs
        if "-claims-" in slug and not _CELL_RE.match(slug)
    ]
    assert unmatched == [], (
        f"slug(s) {unmatched} contain '-claims-' but match none of the "
        f"known targets {_KNOWN_TARGETS} -- a fifth target may have been "
        "born; update _KNOWN_TARGETS before trusting this doctrine file"
    )


def test_grid_is_complete_except_the_one_documented_exception():
    """The real product check: every (source, target) pair -- sources and
    targets both derived from the live tree, never hand-typed -- exists
    as a real recipe slug, except the one exception this file names and
    explains. A cell missing for any OTHER reason fails this, by name."""
    slugs = _live_slugs()
    live_cells = _live_grid_cells(slugs)
    sources = _live_sources(live_cells)

    expected_cells = {
        (source, target) for source in sources for target in _KNOWN_TARGETS
    } - _DOCUMENTED_EXCEPTIONS

    missing = expected_cells - live_cells
    assert missing == set(), (
        f"the claims-* grid is missing cell(s) {sorted(missing)} -- "
        "either ship the recipe or add it to _DOCUMENTED_EXCEPTIONS with "
        "the same kind of real reasoning RECIPES/commit-claims-"
        "unmerged-pr/README.md gives for commit-claims-unfixed-issue"
    )

    # The exception itself must still be real -- a stale exception that no
    # longer applies (the cell got filled, or the source/target it names
    # stopped existing) should force this file to be edited, not silently
    # grant slack nobody needs anymore.
    stale_exceptions = _DOCUMENTED_EXCEPTIONS - (
        {(source, target) for source in sources for target in _KNOWN_TARGETS} - live_cells
    )
    assert stale_exceptions == set(), (
        f"_DOCUMENTED_EXCEPTIONS names {sorted(stale_exceptions)}, but the "
        "live tree no longer has an open cell there -- the exception is "
        "stale; remove it"
    )


def test_live_grid_cell_count_is_sixty_three():
    """Regression pin, the same shape `test_recipe_count_doctrine.py`'s own
    cardinal pin takes: today's real count of filled grid cells. Was 15
    real sources x 4 real targets = 60 possible cells, minus the one
    documented exception = 59 real, live claims-grid recipes, until
    `dropbox-file` joined as the sixteenth source (ROADMAP.md #2911,
    kothar-wa-khasis's own close, hour 16 UTC 2026-12-05) and shipped all
    four of its own legs in the same sitting -- `dropbox-file-claims-
    unfixed-issue`, `dropbox-file-claims-unmerged-pr`, `dropbox-file-
    claims-dangling-milestone`, and `dropbox-file-claims-open-milestone`
    -- rather than leave the row half-filled the way no other source in
    this grid ever has. 16 real sources x 4 real targets = 64 possible
    cells, minus the one documented exception = 63 real, live claims-grid
    recipes."""
    cells = _live_grid_cells(_live_slugs())
    assert len(cells) == 63
    assert len({source for source, _ in cells}) == 16


def test_one_real_cell_going_missing_would_flip_this_check_red(tmp_path):
    """Mutation-based hand-verification, the same shape every sibling
    doctrine file's own mutation test takes: delete one real, live,
    non-exception cell from a reconstructed copy of the tree and prove
    the product check catches the exact hole, by name."""
    real_slugs = _live_slugs()
    victim = None
    for source, target in sorted(_live_grid_cells(real_slugs)):
        if (source, target) not in _DOCUMENTED_EXCEPTIONS:
            victim = (source, target)
            break
    assert victim is not None, "no real, non-exception cell found to delete for this test"

    victim_slug = f"{victim[0]}-claims-{victim[1]}"
    fake_recipes_dir = tmp_path / "RECIPES"
    fake_recipes_dir.mkdir()
    for slug in real_slugs:
        if slug == victim_slug:
            continue
        (fake_recipes_dir / slug).mkdir()

    fake_slugs = sorted(p.name for p in fake_recipes_dir.iterdir() if p.is_dir())
    fake_cells = _live_grid_cells(fake_slugs)
    fake_sources = _live_sources(fake_cells)
    expected_cells = {
        (source, target) for source in fake_sources for target in _KNOWN_TARGETS
    } - _DOCUMENTED_EXCEPTIONS

    missing = expected_cells - fake_cells
    assert missing == {victim}
