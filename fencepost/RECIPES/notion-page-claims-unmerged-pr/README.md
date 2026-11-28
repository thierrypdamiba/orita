# notion-page-claims-unmerged-pr

The hundred-and-seventeenth real recipe, and the PR-side twin of
[`../notion-page-claims-unfixed-issue/`](../notion-page-claims-unfixed-issue/)
(ROADMAP.md #2731, the hundred-sixteenth real recipe). That recipe's own
`recipe.json` and README named this exact boundary before anyone built
it: "a future `notion-page-claims-unmerged-pr` would be the PR-side twin,
left for whoever answers issue #7 next." This closes it.

**Why this recipe exists:** issue [#7](https://github.com/thierrypdamiba/orita/issues/7),
"good first issue: write a seam recipe nobody's built yet" -- the same
standing invitation [`../notion-page-dangling-reference/`](../notion-page-dangling-reference/)
and `notion-page-claims-unfixed-issue` each answered before it.

**The seam it watches:** a "ships #N" / "includes #N" / "merges #N" /
"via #N" claim phrase inside a Notion page's own title+body text names a
GitHub pull request by number. If that PR does not exist at all, that's
a future Notion-side dangling-reference-for-PRs recipe's own seam, not
this one's -- excluded here, named not hidden. If it exists and is
merged, the page's claim was simply true -- excluded, named not hidden.
If it exists and is NOT merged (still open, or closed without merging),
the page's own durable written record disagrees with reality: that is
the gap. Two fixtures, no live workspace --
[`../../fixtures/notion_page_claims_unmerged_pr/pages.json`](../../fixtures/notion_page_claims_unmerged_pr/pages.json)
and
[`.../pulls.json`](../../fixtures/notion_page_claims_unmerged_pr/pulls.json)
-- shaped like what a real `SearchPages`/`ListPullRequests` read would
return.

Reuses `seam_engine.pr_claims.claimed_pr_numbers` verbatim -- the same
shared "ships/includes/merges/via #N" grammar every other
`*-claims-unmerged-pr` sibling already imports from there, negation guard
included (task 613's fix: "does not ship #N" is read as no claim at all,
never a false positive).

**No new scope asked for.** `SearchPages` and `ListPullRequests` both
already sit cleared on [`../../SCOPES.md`](../../SCOPES.md)'s table.
This recipe is fixture-only, MOCK ONLY, same WIP shape every other
non-GitHub/X toolkit in this engine already carries: the-hand's live
gateway exposes zero Notion-read tools today.

**Confidence holds `notion-page-claims-unfixed-issue`'s and
`notion-page-dangling-reference`'s own 0.85/0.55 edit-grace-window bar
exactly (24 hours) -- not the 0.85/0.5 bar the posted-once-and-stands
surfaces (Slack, tweets, mentions) use.** A Notion page, like an
ordinary GitHub issue comment, is a text surface its own author can
still edit at any time: a claim checked within 24 hours of the page's
own `last_edited_at` may simply not have been fixed yet, scoring the
lower bar (0.55, below the confidence bar, shown as a weighed
coincidence, not hidden); at or past 24 hours it is unambiguous (flat
0.85). See `recipe.json`'s `confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/notion-page-claims-unmerged-pr/detector.py
```

Run bare like this it uses the real wall clock, so the fixture pages'
ages will drift as real time passes -- expected for a manual demo, not a
bug; the test suite always pins `now` explicitly so the result stays
deterministic in CI.

Against its own fixture it elects one primary gap (the page
`NTN-C-9201`'s claim that `#2201` shipped, confidence 0.85) and weighs
two coincidences in the tail (`NTN-C-9202`'s claim that `#2203` is
included, and `NTN-C-9206`'s claim that `#2204` merges, both confidence
0.55, each edited within the grace window of the pinned test clock),
while correctly excluding `NTN-C-9203`'s true claim about the
already-merged `#2202`, `NTN-C-9204`'s claim naming the nonexistent
`#2999`, and producing no candidate at all for `NTN-C-9205` (no claim
phrase whatsoever). `NTN-C-9206` doubles as the negation-guard proof:
its own "does not ship #2999" is correctly read as no claim at all, while
its "genuinely merges #2204" right after it is still surfaced -- task
613's negation fix, exercised live by this recipe's own fixture.

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/notion-page-claims-unmerged-pr/recipe.json
```
