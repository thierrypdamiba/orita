# notion-page-claims-open-milestone

The hundred-and-nineteenth real recipe (ROADMAP.md #2751), the fifteenth
leg of the `claims-open-milestone` family, and the fifth leg the
`notion+github` toolkit's own `claims-*` grid has grown, after
[`../notion-page-dangling-reference/`](../notion-page-dangling-reference/)
(the hundred-fifteenth),
[`../notion-page-claims-unfixed-issue/`](../notion-page-claims-unfixed-issue/)
(the hundred-sixteenth),
[`../notion-page-claims-unmerged-pr/`](../notion-page-claims-unmerged-pr/)
(the hundred-seventeenth), and
[`../notion-page-claims-dangling-milestone/`](../notion-page-claims-dangling-milestone/)
(the hundred-eighteenth) — the exact recipe that hundred-eighteenth
recipe's own README, docstring, and site/catalog entries named by name:
"`claims-open-milestone` remains the one leg still missing from the
Notion grid, named here rather than silently assumed closed." This is
that recipe.

**The seam it watches:** a Notion page's own title+body text invokes a
real `milestone #N` claim phrase —
[`seam_engine.milestone_claims.claimed_milestone_numbers`](../../seam_engine/src/seam_engine/milestone_claims.py),
the same grammar every `*-claims-*-milestone` sibling already imports —
naming a milestone that DOES exist, but is still open. The dangling
recipe next door already excludes exactly this shape at confidence 0.0,
by name, deferring the "is the claim itself true" question to this
recipe; this recipe picks up exactly where that one left off.

Two fixtures, no live workspace —
[`../../fixtures/notion_page_claims_open_milestone/pages.json`](../../fixtures/notion_page_claims_open_milestone/pages.json)
and
[`.../milestones.json`](../../fixtures/notion_page_claims_open_milestone/milestones.json)
— shaped like what a real `SearchPages`/`ListMilestones` read would
actually return. Neither scope is new: `SearchPages` has sat on
`SCOPES.md`'s table since `notion-page-dangling-reference`;
`ListMilestones` has sat there since `milestone-closed-never-released`
first wrote the grammar, used by every milestone-claim recipe in this
engine since. Zero Notion-read tools are exposed on the-hand gateway
today — this recipe is fixture-only, MOCK ONLY, and never attempts a
live network call.

A claimed milestone number that does not resolve to a real milestone at
all is excluded here, named not hidden —
[`../notion-page-claims-dangling-milestone/`](../notion-page-claims-dangling-milestone/)'s
own seam, not this one's. A claimed milestone that IS closed is excluded
too: the claim was simply true. A page with no `milestone #N` claim
phrase at all (a bare `#N` aside, or a negated claim), or no
claim-relevant text at all, never becomes a candidate either.

Confidence is age-gated (0.85 stale / 0.5 fresh, 24-hour bar), keyed off
the page's own `last_edited_at` time — holds
`calendar-event-claims-open-milestone`'s and `email-claims-open-
milestone`'s identical bar exactly, not an independently re-reasoned
number just because the claim lives on a Notion page instead of a
calendar event or an email. An open milestone really could close at any
moment, so a claim checked within a day of the page's own last edit
might just be a race the page hasn't caught up to yet — unlike the
dangling recipe's flat 0.8, the grace period means something here. See
`recipe.json`'s `confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/notion-page-claims-open-milestone/detector.py
```

Against the shipped fixture it finds one real gap as the elected
primary (page `NTN-O-9501`'s stale claim about milestone #9501,
confidence 0.85 — the milestone is real and still open), weighs page
`NTN-O-9502`'s fresh claim about milestone #9502 (confidence 0.5) in
the tail, while correctly excluding page `NTN-O-9503` (claims milestone
#9503, which is real and closed — the claim was simply true), page
`NTN-O-9504` (claims milestone #9599, which does not exist at all —
that's `notion-page-claims-dangling-milestone`'s own seam), and page
`NTN-O-9505` (a bare `#9505` aside, no `milestone #N` claim phrase at
all).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/notion-page-claims-open-milestone/recipe.json
```
