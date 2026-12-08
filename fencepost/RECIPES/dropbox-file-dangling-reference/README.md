# dropbox-file-dangling-reference

The hundred-twenty-fifth real recipe, and the twelfth leg of the
dangling-reference family alongside
[`../dangling-issue-reference/`](../dangling-issue-reference/) (commit
messages),
[`../mention-dangling-reference/`](../mention-dangling-reference/) (X
mentions),
[`../release-note-dangling-reference/`](../release-note-dangling-reference/)
(release notes),
[`../issue-body-dangling-reference/`](../issue-body-dangling-reference/)
(issue/PR opening bodies),
[`../milestone-body-dangling-reference/`](../milestone-body-dangling-reference/)
(milestone descriptions),
[`../own-tweet-dangling-reference/`](../own-tweet-dangling-reference/)
(the town's own tweets),
[`../review-comment-dangling-reference/`](../review-comment-dangling-reference/)
(a pull request's own inline review comments),
[`../issue-comment-dangling-reference/`](../issue-comment-dangling-reference/)
(the ordinary issue/PR timeline),
[`../linear-comment-dangling-reference/`](../linear-comment-dangling-reference/)
(a comment left on Linear),
[`../slack-message-dangling-reference/`](../slack-message-dangling-reference/)
(a Slack channel message), and
[`../notion-page-dangling-reference/`](../notion-page-dangling-reference/)
(a Notion page). None of the eleven ever read a file written to Dropbox.

**Why this one, now:** [`../dropbox-file-claims-unfixed-issue/`](../dropbox-file-claims-unfixed-issue/)'s
own docstring named this exact seam as a future recipe's own: *"If the
issue does not exist at all, that is a future `dropbox-file-dangling-
reference`'s own seam, not this one's — excluded here, named not
hidden."* This recipe is that forward pointer, made real. It also closes
a structural gap: every other non-GitHub toolkit this engine reads
(gmail, google_calendar, slack, linear, notion) already carries both a
`*-claims-*` family (a closing-keyword or milestone-phrase claim) AND a
plain `*-dangling-reference` sibling (a bare `#N` with no claim phrase
attached) watching the same text surface. Dropbox had grown all four
`dropbox-file-claims-*` siblings but never this one — the only toolkit
missing its own plain-reference leg.

**The seam it watches:** a bare `#N` inside a Dropbox file's own path or
content text, checked against BOTH the live issue list and the live PR
list — GitHub shares one number sequence between them, so checking only
one would misfire on a perfectly good reference to a merged PR, the
exact crying-wolf failure Ogun's law calls fatal.

**No new scope asked for.** All three scopes this recipe declares —
`SearchFileContent`, `ListIssues`, `ListPullRequests` — were already
cleared on `SCOPES.md`'s oath table before this recipe existed:
`SearchFileContent` since `dropbox-file-claims-dangling-milestone` first
asked for it, the other two since the GitHub row's own founding. Unlike
`notion-page-dangling-reference` (which had to extend `consent.py`,
`SCOPES.md`, and the issue template in the same commit to ask for a brand
new Notion read scope), this recipe's whole toolkit was already fully
cleared by its four `claims-*` siblings. `SCOPES.md`'s existing Dropbox
WIP note already covers this recipe too — no new WIP note needed.

Three fixture lists, no live account —
[`../../fixtures/dropbox_file_dangling_reference/files.json`](../../fixtures/dropbox_file_dangling_reference/files.json),
[`.../issues.json`](../../fixtures/dropbox_file_dangling_reference/issues.json),
and
[`.../pulls.json`](../../fixtures/dropbox_file_dangling_reference/pulls.json)
— shaped like what a live `SearchFileContent` read plus `ListIssues` and
`ListPullRequests` would actually return.

A cross-repo reference (`owner/repo#N`) is never even extracted as a
candidate — that names a different repo's own number space on purpose. A
file with no `#N` reference at all (including an empty-text file) never
becomes a candidate either — it never claims anything about a second
record, so there is no seam to weigh. This recipe imports
`seam_engine.references.referenced_numbers` rather than writing a
thirteenth copy of the same extraction regex — the same "one law, not a
thirteenth copy of it" discipline this whole family already pays for.

**Confidence mirrors `dropbox-file-claims-unfixed-issue` and
`notion-page-dangling-reference` exactly, for the same reason.** A
Dropbox file, like a Notion page or an ordinary GitHub issue comment, is
a text surface its own author can still edit at any time, and a typo'd
`#N` gets corrected in the ordinary course of work constantly, so this
recipe age-gates against the file's own `last_modified_at`: a dangling
reference touched less than 24 hours ago scores 0.55 (may still get
fixed), one that has sat untouched for at least 24 hours scores 0.85
(nobody is coming back for it). See `recipe.json`'s `confidence_notes`
for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/dropbox-file-dangling-reference/detector.py
```

Run bare like this it uses the real wall clock, so the fixture files'
ages will drift as real time passes — expected for a manual demo, not a
bug; the test suite always pins `now` explicitly so the result stays
deterministic in CI.

Against its own fixture it elects exactly one primary gap (the file
`/Fencepost Launch/postmortem-draft.md`'s reference to `#2901`,
confidence 0.85) and weighs one coincidence in the tail (the file
`/Fencepost Launch/sprint-notes-week-50.md`'s reference to `#2902`,
confidence 0.55, modified well inside the 24-hour grace window). It
correctly excludes `/Fencepost Launch/known-issues.md`'s reference to
the real issue `#2810`, `/Fencepost Launch/changelog-draft.md`'s
reference to the real PR `#2820`, a cross-repo reference (in
`/Fencepost Launch/cross-repo-note.md`), an empty-text file
(`/Fencepost Launch/empty-note.md`), and a file whose text carries no
`#N` reference at all (`/Fencepost Launch/onboarding-checklist.md`).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../RECIPES/dropbox-file-dangling-reference/recipe.json
```
