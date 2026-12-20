"""Shared pattern for recipes that read a version string and ask whether it
names a real release or says, in its own vocabulary, "not yet."

`../../RECIPES/manifest-version-never-tagged/detector.py` and `../../RECIPES/
tag-ahead-of-manifest-version/detector.py` both need to recognize a semver
pre-release/build-metadata suffix (`-rc.1`, `-alpha`, `-beta`, `-dev`,
`-SNAPSHOT`, `+build`, `-nightly`) on a version string -- one on a manifest's
own declared version, the other on both a manifest version AND a tag name.
Defined once here, the same "one real definition, every caller imports it"
shape `closing_keywords.CLOSING_KEYWORD_RE`, `pr_claims.claimed_pr_numbers`,
and `milestone_claims.claimed_milestone_numbers` already hold for their own
cross-recipe patterns, instead of each detector hand-typing its own copy --
`tools/duplicate_regex_check.py` (task 397) exists precisely to catch that
second shape before it ships.
"""
from __future__ import annotations

import re

PRERELEASE_MARKER_RE = re.compile(
    r"[-+](rc|alpha|beta|dev|snapshot|pre|nightly|build)\b", re.IGNORECASE
)
