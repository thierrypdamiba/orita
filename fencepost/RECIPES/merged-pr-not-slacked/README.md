# merged-pr-not-slacked

The hundred-twenty-eighth real recipe — the Slack-side twin of
[`../merged-pr-not-tweeted/`](../merged-pr-not-tweeted/) (ROADMAP.md #665,
the twentieth real recipe), and the PR-granularity leg
[`../milestone-closed-not-slacked/`](../milestone-closed-not-slacked/)
(ROADMAP.md #2880, the hundred-twentieth real recipe) could not see from
the milestone level alone.

**The seam it watches:** a GitHub pull request merges, but no message in
the connected Slack workspace's own channel history ever names its
number. `milestone-closed-not-slacked` already brought the "GitHub
shipped, a non-X toolkit stayed silent" shape to Slack — but only for a
milestone's own close. `merged-pr-not-tweeted`'s own docstring makes the
point that most merged PRs in this town's history never get wrapped in a
release or a milestone at all, so a PR can merge, never get wrapped in
anything, and still never reach Slack — invisible to
`milestone-closed-not-slacked` because it only ever reads milestones.
This recipe closes that cell.

Matching is by exact PR-number substring (`#<N>`), digit-boundary
guarded on both sides, shared from
[`seam_engine/mention_number.py`](../../seam_engine/src/seam_engine/mention_number.py)
— the same grammar `merged-pr-not-tweeted` and `issue-closed-not-tweeted`
already import. A Slack announcement of a merge is just as likely to read
"shipped! #4210" as any fixed verb, so the bare-number law is the honest
one here, not `milestone-closed-not-slacked`'s "milestone #N" claim
phrase (which exists to disambiguate a milestone number from an issue or
PR sharing the same number space — a merged PR has no such collision to
guard against).

Two fixtures, no live account —
[`../../fixtures/merged_pr_not_slacked/pulls.json`](../../fixtures/merged_pr_not_slacked/pulls.json)
and
[`../../fixtures/merged_pr_not_slacked/messages.json`](../../fixtures/merged_pr_not_slacked/messages.json)
— shaped like what `ListPullRequests` and `SearchChannelMessages` would
actually return. Both declared scopes already sit on `SCOPES.md`'s
cleared oath table (`ListPullRequests` from every other merged-PR recipe;
`SearchChannelMessages` from `slack-message-claims-unfixed-issue`). No
new scope is asked for anywhere in this recipe.

Confidence is age-gated, mirroring `merged-pr-not-tweeted`'s own 24-hour
announce window exactly: a merge with no matching Slack message within 24
hours scores 0.55 (below the bar — someone may simply not have posted
yet); at or past 24 hours it scores 0.85. See `recipe.json`'s
`confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/merged-pr-not-slacked/detector.py
```

Run bare like this it uses the real wall clock, so the fixture PRs' ages
will drift as real time passes — expected for a manual demo, not a bug;
the test suite pins `now` explicitly so the result stays deterministic in
CI.

It finds one real gap in its own fixture (#4210, confidence 0.85 — merged
stale, never named in Slack) and correctly excludes #4212 (named the day
it merged) and #4213/#4214 (never merged), while #4211 (merged <24h ago)
is weighed and shown in the tail as a coincidence, not hidden and not
electing itself primary.

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/merged-pr-not-slacked/recipe.json
```
