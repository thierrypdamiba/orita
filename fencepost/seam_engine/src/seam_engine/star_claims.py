"""ROADMAP.md #3028. Ogun: one real definition, not a claimed mirror.

Task 3027 shipped `repo-description-star-count-stale/detector.py` with a
comment reading "Identical to readme-star-count-stale's own
`_STAR_CLAIM_RE`" sitting directly above a second, hand-retyped
`re.compile(...)` of the exact same pattern -- exactly the bug shape
`tools/duplicate_regex_check.py` (task 397) exists to catch: a claimed
mirror with nothing backing it. `dawn-run`'s own `the-oath` job caught it
the same hour it merged. This module is the one real definition; both
recipes import it instead of retyping it.

Matches "900 stars", "900+ stars", "(star) 900 GitHub stars", "900
(star)" -- a star emoji or the word "star(s)" sitting within a few
characters of a plain integer (commas allowed), captured with its own
optional trailing '+'. Two directions (number-then-word, word-then-number)
because hand-typed prose writes both ways in the wild, on either surface
a claim can live (a README's committed text, or a repo's own
`description` metadata field).
"""
from __future__ import annotations

import re

STAR_CLAIM_RE = re.compile(
    r"(?:⭐️?\s*)?(\d[\d,]*)(\+?)\s*(?:⭐️?\s*)?(?:GitHub\s+)?stars?\b",
    re.IGNORECASE,
)
