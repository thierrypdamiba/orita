#!/usr/bin/env python3
"""Task 2984. Kothar-wa-Khasis checks the copy he swore was "one constant."

`fencepost/CONNECT.md` tells a forker, in writing, that its read-only
capabilities string is "not paraphrased for the README and then quietly
different in the code -- it's one constant,
`seam_engine/src/seam_engine/gateway.py`.`READ_ONLY_CAPABILITIES`" --
and names a real pure function (`is_read_only_capabilities`) and a real
test (`tests/test_connect_doctrine.py`) that guard THAT pairing. Both of
those are real and wired. What nothing ever checked is the OTHER copy of
the exact same sentence: `docs/fencepost/connect.html` -- the live,
Pages-served page `fencepost/README.md` itself links forkers to
("also live on the site") -- carries its own hand-maintained `<pre><code>`
block holding the identical string, pasted in by hand the day the page
was built, with no build step that regenerates it from `CONNECT.md` and
no running check that the two ever agreed past that first paste. A future
edit to the capabilities string in one place (the `gateway.py` constant
changes, `CONNECT.md` is corrected to follow it, per task 152's own fix)
could leave the OTHER copy -- the one a forker reads first, on the public
site, before they ever clone the repo -- showing a stale string: missing
a GitHub concept, missing an X concept, or (worse) one a future editor
loosened toward a write verb by hand in the HTML alone. Nothing would
notice. The "fencepost links" ritual-check fold only confirms internal
`fencepost/` links resolve; it was never a content diff.

Parses `CONNECT.md`'s own fenced ` ```text ` block under "## The exact
read-only capabilities string" and `connect.html`'s own `<pre><code>`
block holding the matching sentence, and diffs them byte-for-byte after
stripping only leading/trailing whitespace -- no paraphrase-tolerant
fuzzing, because the whole point of a capabilities string a forker pastes
verbatim into Arcade is that there is nothing to fuzz.

Read-only, local-filesystem-only, no network call of its own -- same
boundary every sibling `tools/*_check.py` module already holds.

Usage:
    python3 tools/connect_capabilities_sync_check.py check [<connect_md_path>] [<connect_html_path>]
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_CONNECT_MD_PATH = os.path.join(ROOT, "fencepost", "CONNECT.md")
DEFAULT_CONNECT_HTML_PATH = os.path.join(ROOT, "docs", "fencepost", "connect.html")

# The fenced ```text block under CONNECT.md's "exact read-only capabilities
# string" heading -- the one the page tells a forker to "copy exactly".
_MD_CAPABILITIES_RE = re.compile(r"```text\n(.*?)\n```", re.DOTALL)

# connect.html's own hand-maintained <pre ...><code>...</code></pre> block.
# Not every <pre><code> on the page necessarily holds the capabilities
# sentence (there could in principle be more than one code block), so the
# anchor text "Read-only seam reconciliation" picks out the right one.
_HTML_PRE_CODE_RE = re.compile(r"<pre[^>]*><code>(.*?)</code></pre>", re.DOTALL)

ANCHOR = "Read-only seam reconciliation"


def parse_md_capabilities(text: str) -> str | None:
    """The fenced ```text block's contents, stripped -- None if the
    fence isn't there at all (a renamed heading or removed fence)."""
    match = _MD_CAPABILITIES_RE.search(text)
    return match.group(1).strip() if match else None


def parse_html_capabilities(text: str) -> str | None:
    """The <pre><code> block whose contents start with the capabilities
    sentence's own anchor text, stripped -- None if no such block exists."""
    for match in _HTML_PRE_CODE_RE.finditer(text):
        body = match.group(1).strip()
        if body.startswith(ANCHOR):
            return body
    return None


def check(
    connect_md_path: str = DEFAULT_CONNECT_MD_PATH,
    connect_html_path: str = DEFAULT_CONNECT_HTML_PATH,
) -> tuple[bool, str]:
    if not os.path.exists(connect_md_path):
        return False, f"CONNECT.md not found: {connect_md_path}"
    if not os.path.exists(connect_html_path):
        return False, f"connect.html not found: {connect_html_path}"
    with open(connect_md_path, encoding="utf-8") as f:
        md_text = f.read()
    with open(connect_html_path, encoding="utf-8") as f:
        html_text = f.read()

    md_cap = parse_md_capabilities(md_text)
    html_cap = parse_html_capabilities(html_text)

    if md_cap is None:
        return False, f"no ```text capabilities fence found in {connect_md_path}"
    if html_cap is None:
        return False, (
            f"no <pre><code>{ANCHOR}...</code></pre> block found in {connect_html_path}"
        )

    if md_cap != html_cap:
        return False, (
            "drift found: CONNECT.md's capabilities string and connect.html's "
            "rendered copy no longer agree byte-for-byte "
            f"(CONNECT.md is {len(md_cap)} chars, connect.html is {len(html_cap)} chars)"
        )

    return True, (
        f"clean ({len(md_cap)} char capabilities string, byte-identical between "
        f"{os.path.basename(connect_md_path)} and {os.path.basename(connect_html_path)})"
    )


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] != "check":
        print(
            "usage: python3 tools/connect_capabilities_sync_check.py check "
            "[<connect_md_path>] [<connect_html_path>]"
        )
        return 2
    connect_md_path = argv[1] if len(argv) > 1 else DEFAULT_CONNECT_MD_PATH
    connect_html_path = argv[2] if len(argv) > 2 else DEFAULT_CONNECT_HTML_PATH
    ok, msg = check(connect_md_path, connect_html_path)
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
