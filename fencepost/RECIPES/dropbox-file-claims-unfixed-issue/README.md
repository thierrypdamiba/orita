# dropbox-file-claims-unfixed-issue

The hundred-and-twenty-first real recipe, and the first Dropbox leg of
the claims-unfixed-issue family:
[`../notion-page-claims-unfixed-issue/`](../notion-page-claims-unfixed-issue/)
watches the identical shape one platform over, against a Notion page;
[`../tweet-claims-unfixed-issue/`](../tweet-claims-unfixed-issue/) and
[`../release-claims-unfixed-issue/`](../release-claims-unfixed-issue/)
watch it against a tweet and a release body. No recipe before this one
has ever read a Dropbox file. This is also the eighth toolkit this
engine has ever named at all (after github, x, gmail, google_calendar,
slack, linear, notion -- `CONTRIBUTING.md`'s own "New toolkits" section,
the same citation every toolkit before this one already gives).

**Why this recipe exists:** issue [#7](https://github.com/thierrypdamiba/orita/issues/7),
"good first issue: write a seam recipe nobody's built yet" -- the same
standing invitation `notion-page-dangling-reference` and
`notion-page-claims-unfixed-issue` already answered for Notion. This
answers it for a toolkit no recipe had touched at all.

**The seam it watches:** a closing-keyword phrase (`fixes #N` / `closes
#N` / `resolves #N`, both tenses) inside a shared Dropbox file's own text
(a status doc, a spec, a sprint-notes page — anything a team keeps as a
durable written record) names a GitHub issue by number. If that issue
does not exist at all, that is a future `dropbox-file-dangling-
reference`'s own seam, not this one's — excluded here, named not hidden.
If it exists and is closed, the file's claim was simply true — excluded,
named not hidden. If it exists and is still open, the file's own durable
written record disagrees with reality: that is the gap. Two fixtures, no
live account —
[`../../fixtures/dropbox_file_claims_unfixed_issue/files.json`](../../fixtures/dropbox_file_claims_unfixed_issue/files.json)
and
[`.../issues.json`](../../fixtures/dropbox_file_claims_unfixed_issue/issues.json)
— shaped like what a real `SearchFileContent`/`ListIssues` read would
return.

Reuses `seam_engine.closing_keywords.CLOSING_KEYWORD_RE` verbatim — the
same shared grammar every claims-unfixed-issue sibling already imports
from there.

**Asks the oath for one new scope.** `SearchFileContent` is cleared the
same way `SearchPages`/`SearchChannelMessages`/`SearchIssueComments` were
before it — see [`../../SCOPES.md`](../../SCOPES.md)'s table and its own
WIP note (ROADMAP.md #2911). `ListIssues` already sat cleared on the
GitHub row. This recipe is fixture-only, MOCK ONLY, same WIP shape every
other non-GitHub/X toolkit in this engine already carries — except one
step further from live than its siblings: no Dropbox app has ever been
connected on the-hand's live gateway at all (the Slack/Linear notes found
a connected-but-unwired upstream app; this one has neither yet, named
plainly, not overstated).

A claimed issue that doesn't exist at all is excluded here, named not
hidden — that broken reference belongs to a future `dropbox-file-
dangling-reference`'s own seam, not this one's. A claimed issue that IS
closed is excluded too — the claim was simply true. Only the issue
tracker is checked, not the PR tracker, by design, mirroring the
family's existing release-vs-tweet split between claims-unfixed-issue
(issues) and claims-unmerged-pr (PRs); a future
`dropbox-file-claims-unmerged-pr` would be the PR-side twin, left for
whoever answers issue #7 next.

**Confidence holds `notion-page-claims-unfixed-issue`'s own 0.85/0.55
edit-grace-window bar exactly (24 hours).** A Dropbox file, like a Notion
page, is a text surface its owner can still edit at any time: a claim
checked within 24 hours of the file's own `last_modified_at` may simply
not have been fixed yet, scoring the lower bar (0.55, below the
confidence bar, shown as a weighed coincidence, not hidden); at or past
24 hours it is unambiguous (flat 0.85). See `recipe.json`'s
`confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/dropbox-file-claims-unfixed-issue/detector.py
```

Run bare like this it uses the real wall clock, so the fixture files'
ages will drift as real time passes — expected for a manual demo, not a
bug; the test suite always pins `now` explicitly so the result stays
deterministic in CI.

Against its own fixture it elects one primary gap (the file
`/Fencepost Launch/status-doc.md`'s claim that `#2201` is fixed,
confidence 0.85) and weighs one coincidence in the tail (the file
`/Fencepost Launch/sprint-notes-week-9.md`'s claim that `#2203` is
resolved, confidence 0.55, modified a few hours before the pinned test
clock), while correctly excluding `known-issues.md`'s true claim about
the already-closed `#2202`, `changelog-draft.md`'s claim naming the
nonexistent `#2999`, and producing no candidate at all for
`onboarding-checklist.md` (no closing-keyword claim whatsoever).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/dropbox-file-claims-unfixed-issue/recipe.json
```
