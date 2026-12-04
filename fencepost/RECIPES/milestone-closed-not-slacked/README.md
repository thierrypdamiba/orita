# milestone-closed-not-slacked

The hundred-twentieth real recipe — the Slack-side twin of
[`../milestone-closed-not-tweeted/`](../milestone-closed-not-tweeted/)
(ROADMAP.md #390, the nineteenth real recipe and the first cross-toolkit
one), and issue #7's own standing invitation ("write a seam recipe
nobody's built yet").

**The seam it watches:** a GitHub milestone closes, but no message in the
connected Slack workspace's own channel history ever names it. Every
existing Slack recipe
([`../slack-message-claims-open-milestone/`](../slack-message-claims-open-milestone/)
and its four siblings) reads the OTHER direction — a Slack message
claiming a stale GitHub state. This recipe is the first to bring the
"GitHub shipped, the toolkit stayed silent" shape — already proved for X
by `milestone-closed-not-tweeted` and its five siblings — to a second
toolkit. Matches by the same `milestone #N` claim phrase every sibling
already shares from
[`seam_engine/milestone_claims.py`](../../seam_engine/src/seam_engine/milestone_claims.py),
checked against a Slack message's own text instead of a tweet's.

Two fixtures, no live account —
[`../../fixtures/milestone_closed_not_slacked/milestones.json`](../../fixtures/milestone_closed_not_slacked/milestones.json)
and
[`../../fixtures/milestone_closed_not_slacked/messages.json`](../../fixtures/milestone_closed_not_slacked/messages.json)
— shaped like what `ListMilestones` and `SearchChannelMessages` would
actually return. Both declared scopes already sit on `SCOPES.md`'s
cleared oath table (`ListMilestones` from every other milestone-claim
recipe; `SearchChannelMessages` from `slack-message-claims-unfixed-issue`,
the first recipe to clear it). No new scope is asked for anywhere in this
recipe.

Confidence is age-gated, mirroring `milestone-closed-not-tweeted`'s own
24-hour announce window exactly: a milestone closed under 24 hours ago
with no announcing Slack message yet scores 0.55 (below the bar — someone
may simply not have posted yet); at or past 24 hours it scores 0.85. See
`recipe.json`'s `confidence_notes` for the full reasoning.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/milestone-closed-not-slacked/detector.py
```

Run bare like this it uses the real wall clock, so the fixture milestones'
ages will drift as real time passes — expected for a manual demo, not a
bug; the test suite pins `now` explicitly so the result stays
deterministic in CI.

It finds one real gap in its own fixture (#4201, confidence 0.85 — closed
stale, never named in Slack) and correctly excludes #4203 (named the day
it closed) and #4204 (still open), while #4202 (closed <24h ago) is
weighed and shown in the tail as a coincidence, not hidden and not
electing itself primary.

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/milestone-closed-not-slacked/recipe.json
```
