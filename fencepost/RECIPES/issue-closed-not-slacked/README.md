# issue-closed-not-slacked

The hundred-twenty-ninth real recipe — the Slack-side twin of
[`../issue-closed-not-tweeted/`](../issue-closed-not-tweeted/)
(ROADMAP.md #398, the twenty-first real recipe), completing the Slack leg
of the "shipped, never announced" family at issue granularity — the same
shape [`../milestone-closed-not-slacked/`](../milestone-closed-not-slacked/)
(ROADMAP.md #2880) and [`../merged-pr-not-slacked/`](../merged-pr-not-slacked/)
(ROADMAP.md #3172) already built for a milestone's close and a PR's merge.

**The seam it watches:** a GitHub issue closes, but no message in the
connected Slack workspace's own channel history ever names its number. An
issue closing is its own real, user-facing event — a bug fixed, a feature
delivered — with no second GitHub record it has to acquire before it
becomes announceable, the identical argument `issue-closed-not-tweeted`'s
own docstring already makes for X.

Matching is by exact issue-number substring (`#N`), digit-boundary guarded
on both sides via the shared
[`seam_engine/mention_number.py`](../../seam_engine/src/seam_engine/mention_number.py)
— imported, not retyped. Both declared scopes already sit on `SCOPES.md`'s
cleared oath table (`ListIssues` from nearly every recipe in this engine;
`SearchChannelMessages` from `slack-message-claims-unfixed-issue`, the
first recipe to clear it). No new scope is asked for anywhere in this
recipe.

Two fixtures, no live account —
[`../../fixtures/issue_closed_not_slacked/issues.json`](../../fixtures/issue_closed_not_slacked/issues.json)
and
[`../../fixtures/issue_closed_not_slacked/messages.json`](../../fixtures/issue_closed_not_slacked/messages.json)
— shaped like what `ListIssues` and `SearchChannelMessages` would actually
return.

Confidence is age-gated, mirroring `issue-closed-not-tweeted`'s own
24-hour announce window exactly: a close with no matching Slack message
within 24 hours scores 0.55 (below the bar — someone may simply not have
posted yet); at or past 24 hours it scores a flat 0.85. See `recipe.json`'s
`confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/issue-closed-not-slacked/detector.py
```

Run bare like this it uses the real wall clock, so the fixture issues'
ages will drift as real time passes — expected for a manual demo, not a
bug; the test suite pins `now` explicitly so the result stays
deterministic in CI.

It finds one real gap in its own fixture (#4301, confidence 0.85 — closed
stale, never named in Slack) and correctly excludes #4302 (named the day
it closed) and #4304 (still open), while #4303 (closed <24h before the
test suite's own pinned `now`, and only brushed by an unrelated, longer
`#43023` mention — not a real match) is weighed and shown in the tail as
a coincidence, not hidden and not electing itself primary.

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/issue-closed-not-slacked/recipe.json
```
