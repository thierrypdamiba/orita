# dropbox-file-claims-dangling-milestone

The hundred-and-twenty-third real recipe: a shared Dropbox file's own
text invokes a "milestone #N" claim phrase, but no milestone with that
number exists at all. The Dropbox-side twin of
[`../notion-page-claims-dangling-milestone/`](../notion-page-claims-dangling-milestone/)
and every other `*-claims-dangling-milestone` sibling -- the third leg
the Dropbox toolkit's own claims-* grid has grown, after
[`../dropbox-file-claims-unfixed-issue/`](../dropbox-file-claims-unfixed-issue/)
(ROADMAP.md #2911) and
[`../dropbox-file-claims-unmerged-pr/`](../dropbox-file-claims-unmerged-pr/).

**The seam it watches:** a "milestone #N" claim phrase inside a shared
Dropbox file's own text names a milestone number that does not exist at
all. If the number DOES resolve to a real milestone (open or closed,
this recipe does not care which), the claim is excluded, named not
hidden -- whether that claim is TRUE is
[`../dropbox-file-claims-open-milestone/`](../dropbox-file-claims-open-milestone/)'s
own seam, not this one's.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim.

**Asks the oath for no new scope.** `SearchFileContent` and
`ListMilestones` both already sit cleared.

**Confidence is flat (0.8), not age-gated** -- mirrors every other
`*-claims-dangling-milestone` sibling: an OPEN milestone could close at
any moment, so a fresh claim about an open one might just be a race the
file hasn't caught up to yet -- but a milestone number that does not
exist right now will not spontaneously start existing later no matter
how long the file sits un-re-edited.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/dropbox-file-claims-dangling-milestone/detector.py
```

Against its own fixture it elects one primary gap (the file
`/Fencepost Launch/roadmap-doc.md`'s claim about the nonexistent
milestone `#9`, confidence 0.8), while correctly excluding
`status-doc-2.md`'s claim about the real, open milestone `#7` and
producing no candidate at all for `onboarding-checklist-3.md` (no
milestone claim whatsoever).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/dropbox-file-claims-dangling-milestone/recipe.json
```
