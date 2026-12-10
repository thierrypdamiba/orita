# repo-description-star-count-stale

The hundred-twenty-sixth real recipe (ROADMAP.md #3027). The repository's
own `GetRepository` description field carries a hand-typed prose
star-count claim that has fallen behind the live count.

**The seam it watches:** a repo's one-line `description` field — the
text GitHub renders at the top of the repo page and in every search
result — often gets typed once, by hand, in a settings form: "An
agents-in-a-box starter kit ⭐ 900 stars and climbing." A real, true
sentence the day it was typed. Nothing on either side ever comes back to
check it again. `GetRepository` alone shows what the description
currently says; `CountStargazers` alone shows what the live count
currently is — only holding both at once shows the gap.

Distinct from the closest sibling,
[`../readme-star-count-stale/`](../readme-star-count-stale/) (task 1647):
that recipe watches the identical claim shape, but inside README.md (and
any other committed file read via `GetFileContents`). This recipe watches
a different surface entirely — unversioned repo *metadata*, not file
content, edited in a GitHub settings form rather than a commit. A repo
can keep its README's star claim perfectly current while its description
field, edited on a different day in a different place, drifts
independently — two entirely separate gaps, on two entirely separate
surfaces, neither implying the other.

A trailing `+` on a claimed number ("900+ stars") is read as an at-least
claim, not an exact one — not exempted outright, but a live count only
slightly above the claimed floor is still a true statement, not a gap.
The staleness floor is the identical `max(25, 5%)` of the claimed number
`readme-star-count-stale` already uses, so a one- or two-star drift is
ordinary clock skew, never crying wolf over noise (Ogun's law).

Two fixtures, no live account —
[`../../fixtures/repo_description_star_count_stale/repo.json`](../../fixtures/repo_description_star_count_stale/repo.json)
and
[`../../fixtures/repo_description_star_count_stale/stargazers.json`](../../fixtures/repo_description_star_count_stale/stargazers.json)
— shaped like what `GetRepository`/`CountStargazers` would actually
return. Both scopes already sat on `SCOPES.md`'s cleared oath table
before this recipe. No new scope is asked for anywhere in this recipe.

Confidence is flat 0.7 on a surfaced gap — the same discipline
`readme-star-count-stale` uses for the identical claim shape on a
different surface. A claim that already matches or exceeds the live
count is excluded at confidence 0.0; a description carrying no star
claim at all is excluded outright — there is no claim to have gone stale.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/repo-description-star-count-stale/detector.py
```

It finds one real gap in its own fixture as the elected primary
(the description claiming 900 stars against a live count of 1250,
confidence 0.7, 350 past the claim).

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../RECIPES/repo-description-star-count-stale/recipe.json
```
