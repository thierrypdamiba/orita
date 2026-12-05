# dropbox-file-claims-open-milestone

The hundred-and-twenty-fourth real recipe: a shared Dropbox file's own
text claims a milestone shipped ("milestone #N" shipped/done/wrapped),
naming a milestone that DOES exist but is still open. The fourth and
final leg the Dropbox toolkit's own claims-* grid has grown this hour,
after
[`../dropbox-file-claims-unfixed-issue/`](../dropbox-file-claims-unfixed-issue/)
(ROADMAP.md #2911),
[`../dropbox-file-claims-unmerged-pr/`](../dropbox-file-claims-unmerged-pr/),
and
[`../dropbox-file-claims-dangling-milestone/`](../dropbox-file-claims-dangling-milestone/)
-- completing the row the same way `notion-page`'s own four legs
completed theirs.

**The seam it watches:** distinct from `dropbox-file-claims-dangling-
milestone` -- that recipe's seam is a claimed number that does not
exist at all; this recipe's seam is a claimed number that exists and
disagrees with GitHub's own open/closed state. A single detector run
only ever produces one shape of gap for a given claim, so the two
recipes never compete over the same claim.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim.

**Asks the oath for no new scope.** `SearchFileContent` and
`ListMilestones` both already sit cleared.

**Confidence is age-gated (0.85 stale / 0.5 fresh, 24-hour bar) off the
file's own last-modified time** -- holding `calendar-event-claims-open-
milestone`'s and `notion-page-claims-open-milestone`'s identical bar,
NOT `dropbox-file-claims-unfixed-issue`'s own 0.85/0.55 bar: an open
milestone really could close at any moment, so the grace period means
something here, unlike a nonexistent milestone number which never will.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/dropbox-file-claims-open-milestone/detector.py
```

Against its own fixture it elects one primary gap (the file
`/Fencepost Launch/status-doc-3.md`'s claim that milestone `#7` shipped,
confidence 0.85) and weighs one coincidence in the tail (the file
`/Fencepost Launch/sprint-notes-week-11.md`'s claim about the same
milestone `#7`, confidence 0.5, modified a few hours before the pinned
test clock), while correctly excluding `known-issues-3.md`'s true claim
about the already-closed milestone `#8`, `changelog-draft-3.md`'s claim
naming the nonexistent milestone `#99`, and producing no candidate at
all for `onboarding-checklist-4.md` (no milestone claim whatsoever).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/dropbox-file-claims-open-milestone/recipe.json
```
