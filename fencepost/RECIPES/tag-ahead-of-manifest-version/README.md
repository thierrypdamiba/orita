# tag-ahead-of-manifest-version

The hundred-twenty-seventh real recipe (ROADMAP.md #3169). A git tag
already shipped a newer release, but the project's own version manifest
(`pyproject.toml`, `package.json`, `Cargo.toml`, or any sibling file
carrying a `version` field) still names the OLD one.

**The seam it watches:** `git tag` plus a push makes a release number
public the instant it lands -- nothing about that push touches the
manifest file that is supposed to track it. The reverse of
[`../manifest-version-never-tagged/`](../manifest-version-never-tagged/),
which watches the same two sources starting from the manifest side (a
version was bumped, no tag ever followed). This recipe starts from the
tag side: a release already went out, a human or a release bot already
called it done, and the file every clone, Dockerfile `ARG`, or `--version`
flag actually reads still names the release before it. `GetFileContents`
alone shows what the manifest currently declares; `ListTags` alone shows
what was pushed -- only holding both at once, ordered, shows the gap.

**Ordering, not exact-match.** Unlike the exact-string matches every
sibling recipe relies on, this one has to ask "which came first" --  a
bare `(major, minor, patch)` integer-tuple comparison, never a fuzzy
guess. A tag or a manifest version that doesn't parse as a clean,
non-prerelease `X.Y.Z` never enters the comparison pool at all -- skipped
structurally, no candidate produced, no claim made about it either way. A
pre-release/build-metadata-suffixed manifest version (`2.0.0-rc.1`) is
excluded outright, named not hidden: the author already said, in the
string itself, that it isn't released yet, so there is no claim of being
"caught up" for a real tag to outrun.

Age-gated the same way
[`../tag-never-released/`](../tag-never-released/) gates its own seam: a
tag pushed within the last 24 hours still surfaces, named not hidden, but
scores 0.45 -- below `ranking.CONFIDENCE_BAR` (0.70), because a human may
be mid-bump, about to commit the manifest update within the day. At or
past 24 hours it scores a flat 0.70 -- right at the bar, not above it,
because this recipe asks for one more inferential step (an ordering
judgment across two independently-typed strings) than the exact-match
siblings it borrows its shape from.

Two fixtures, no live account --
[`../../fixtures/tag_ahead_of_manifest_version/manifest_versions.json`](../../fixtures/tag_ahead_of_manifest_version/manifest_versions.json)
and
[`../../fixtures/tag_ahead_of_manifest_version/tags.json`](../../fixtures/tag_ahead_of_manifest_version/tags.json)
-- shaped like what `GetFileContents`/`ListTags` would actually return.
Neither scope is new: both already sit on `SCOPES.md`'s cleared oath
table under the `github` row, and both are already exercised by
`../manifest-version-never-tagged/`.

Run it yourself:

```
cd fencepost/seam_engine
PYTHONPATH=src uv run python ../RECIPES/tag-ahead-of-manifest-version/detector.py
```

It finds one real gap in its own fixture as the elected primary
(`pyproject.toml` still at `1.3.0`, five days after tag `v1.4.0` shipped,
confidence 0.70), while correctly excluding `Cargo.toml` at `1.4.0`
(already caught up to the latest tagged release) and `package.json` at
`2.0.0-rc.1` (its own suffix already says "not released yet"). A third
tag, `v1.5.0-rc.1`, is skipped structurally from the comparison pool --
a prerelease tag names no real release to be ahead of anything.

Check the manifest against the oath and the schema the same way CI will:

```
uv run python -m seam_engine.recipes check ../../RECIPES/tag-ahead-of-manifest-version/recipe.json
```
