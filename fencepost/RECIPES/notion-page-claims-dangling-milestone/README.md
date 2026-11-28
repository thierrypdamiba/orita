# notion-page-claims-dangling-milestone

The hundred-and-eighteenth real recipe, and the fourth Notion leg of the
claims-* grid:
[`../notion-page-dangling-reference/`](../notion-page-dangling-reference/)
(the hundred-fifteenth) opened Notion as a read source for the
dangling-reference family; [`../notion-page-claims-unfixed-issue/`](../notion-page-claims-unfixed-issue/)
(the hundred-sixteenth) and [`../notion-page-claims-unmerged-pr/`](../notion-page-claims-unmerged-pr/)
(the hundred-seventeenth) grew the claims-* family's issue and PR legs.
Neither of those, nor any other Notion recipe, has ever read a "milestone
#N" claim phrase, or opened `ListMilestones`. This recipe is the Notion
leg of the much older `*-claims-dangling-milestone` family --
[`../calendar-event-claims-dangling-milestone/`](../calendar-event-claims-dangling-milestone/),
[`../commit-claims-dangling-milestone/`](../commit-claims-dangling-milestone/),
[`../email-claims-dangling-milestone/`](../email-claims-dangling-milestone/),
and eleven other siblings across issue-body, issue-comment,
linear-comment, mention, milestone, readme, release, repo-description,
review-comment, slack-message, and tweet surfaces -- the fifteenth leg of
that family overall.

**Why this recipe exists:** before writing it, every one of the 117
existing recipes' own `recipe.json`s was grepped for its `toolkit` field
to confirm the gap rather than assume it. `notion+github` names exactly
three recipes today, and none of their own detectors ever imports
`seam_engine.milestone_claims`. Notion is a newer toolkit than Calendar
or Gmail (both of which already closed this identical gap for their own
surfaces); this closes the fourth of Notion's five possible `claims-*`
legs. `claims-open-milestone` is the one leg still missing from the
Notion grid -- named here, not silently assumed closed, left for whoever
answers it next.

**The seam it watches:** a "milestone #N" claim phrase inside a Notion
page's own title+body text names a milestone number. If no milestone
with that number exists at all, that's the gap -- a durable written
record naming something that was never real to begin with. If the
number DOES resolve to a real milestone, open or closed, the claim is
excluded, named not hidden: whether that claim is actually TRUE is a
future `notion-page-claims-open-milestone`'s own seam, not this one's.
Two fixtures, no live workspace --
[`../../fixtures/notion_page_claims_dangling_milestone/pages.json`](../../fixtures/notion_page_claims_dangling_milestone/pages.json)
and
[`.../milestones.json`](../../fixtures/notion_page_claims_dangling_milestone/milestones.json)
-- shaped like what a real `SearchPages`/`ListMilestones` read would
return.

Reuses `seam_engine.milestone_claims.claimed_milestone_numbers` verbatim
-- the same shared "milestone #N" grammar, negation guard included,
every `*-claims-*-milestone` sibling already imports -- rather than a
copy retyped a second time for the Notion toolkit specifically.

**No new scope asked for.** `SearchPages` and `ListMilestones` both
already sit cleared on [`../../SCOPES.md`](../../SCOPES.md)'s table --
`SearchPages` since `notion-page-dangling-reference`, `ListMilestones`
since `milestone-closed-never-released` first wrote the grammar. This
recipe is fixture-only, MOCK ONLY, same WIP shape every other
non-GitHub/X toolkit in this engine already carries: the-hand's live
gateway exposes zero Notion-read tools today.

**Confidence is flat (0.8), not age-gated** -- mirrors every other
`*-claims-dangling-milestone` sibling's own reasoning, not
`notion-page-claims-unfixed-issue`'s own 24-hour age-gated 0.85/0.55 bar:
an OPEN milestone could close at any moment, so a fresh claim about one
might just be a race the page hasn't caught up to yet, but a milestone
number that does not exist right now will not spontaneously start
existing later no matter how long the page sits un-re-edited. See
`recipe.json`'s `confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/notion-page-claims-dangling-milestone/detector.py
```

Against its own fixture it elects one primary gap (the page
`NTN-C-9201`'s claim that milestone `#9401` exists, confidence 0.8),
while correctly excluding `NTN-C-9202`'s true claim about the real,
open milestone `#9402`, `NTN-C-9203`'s negated claim ("we haven't hit
milestone #9403 yet" extracts no claim at all), and producing no
candidate at all for `NTN-C-9204` (no milestone claim whatsoever).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/notion-page-claims-dangling-milestone/recipe.json
```
