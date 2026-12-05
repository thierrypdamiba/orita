# dropbox-file-claims-unmerged-pr

The hundred-and-twenty-second real recipe, and the PR-side twin of
[`../dropbox-file-claims-unfixed-issue/`](../dropbox-file-claims-unfixed-issue/)
(ROADMAP.md #2911, the hundred-twenty-first): that recipe's own docstring
and README named this exact boundary before anyone built it -- "a future
dropbox-file-claims-unmerged-pr would be the PR-side twin, not folded
into this one." This is that future hour, built in the same sitting: the
second leg the Dropbox toolkit's own claims-* grid has grown.

**The seam it watches:** a claim phrase (`ships #N` / `includes #N` /
`merges #N` / `via #N`) inside a shared Dropbox file's own text names a
GitHub pull request by number. If that PR does not exist at all, that is
a future Dropbox-side dangling-reference-for-PRs recipe's own seam, not
this one's -- excluded here, named not hidden. If it exists and is
merged, the file's claim was simply true -- excluded, named not hidden.
If it exists and is NOT merged (still open, or closed without merging),
the file's own durable written record disagrees with GitHub's real
record. Two fixtures, no live account --
[`../../fixtures/dropbox_file_claims_unmerged_pr/files.json`](../../fixtures/dropbox_file_claims_unmerged_pr/files.json)
and
[`.../pulls.json`](../../fixtures/dropbox_file_claims_unmerged_pr/pulls.json).

Reuses `seam_engine.pr_claims.claimed_pr_numbers` verbatim -- the same
shared grammar every other `*-claims-unmerged-pr` sibling already
imports from there.

**Asks the oath for no new scope.** `SearchFileContent` sat cleared on
[`../../SCOPES.md`](../../SCOPES.md)'s table since
`dropbox-file-claims-unfixed-issue`; `ListPullRequests` already sat
cleared under the GitHub row. Fixture-only, MOCK ONLY, same WIP shape
every other non-GitHub/X toolkit in this engine already carries.

**Confidence holds `dropbox-file-claims-unfixed-issue`'s and
`notion-page-claims-unmerged-pr`'s own 0.85/0.55 edit-grace-window bar
exactly (24 hours)** -- not the 0.85/0.5 bar a posted-once surface (a
tweet, a Slack message) uses. A Dropbox file, like a Notion page, is a
text surface its owner can still edit at any time.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/dropbox-file-claims-unmerged-pr/detector.py
```

Against its own fixture it elects one primary gap (the file
`/Fencepost Launch/release-plan.md`'s claim that `#2301` shipped,
confidence 0.85) and weighs one coincidence in the tail (the file
`/Fencepost Launch/sprint-notes-week-10.md`'s claim that `#2303`
shipped, confidence 0.55), while correctly excluding `known-issues-2.md`'s
true claim about the already-merged `#2302`, `changelog-draft-2.md`'s
claim naming the nonexistent `#2999`, and producing no candidate at all
for `onboarding-checklist-2.md` (no claim-phrase reference whatsoever).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/dropbox-file-claims-unmerged-pr/recipe.json
```
