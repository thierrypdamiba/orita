"""Task 2984. Proves tools/connect_capabilities_sync_check.py actually
catches drift between CONNECT.md's capabilities string and connect.html's
hand-maintained copy of it -- not just asserts "clean" against today's
real files, which would pass even if the parser silently matched nothing.
"""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ccsc = _load("connect_capabilities_sync_check", os.path.join(ROOT, "tools", "connect_capabilities_sync_check.py"))

REAL_CONNECT_MD = os.path.join(ROOT, "fencepost", "CONNECT.md")
REAL_CONNECT_HTML = os.path.join(ROOT, "docs", "fencepost", "connect.html")

CAP_STRING = (
    "Read-only seam reconciliation: list and read GitHub repository "
    "metadata and issues. Never create, update, or modify anything on "
    "any connected account."
)

GOOD_MD = f"""# Fork & Connect Your Own

## The exact read-only capabilities string

Copy it exactly:

```text
{CAP_STRING}
```

That's the whole capabilities argument.
"""

GOOD_HTML = f"""<!doctype html>
<html><body>
  <p>Paste this into Arcade:</p>
  <pre class="overflow" style="white-space:pre-wrap"><code>{CAP_STRING}</code></pre>
  <p>more text</p>
</body></html>
"""


class ParseMdCapabilitiesCase(unittest.TestCase):
    def test_parses_the_fenced_block(self):
        self.assertEqual(ccsc.parse_md_capabilities(GOOD_MD), CAP_STRING)

    def test_missing_fence_returns_none(self):
        self.assertIsNone(ccsc.parse_md_capabilities("# nothing here"))


class ParseHtmlCapabilitiesCase(unittest.TestCase):
    def test_parses_the_pre_code_block(self):
        self.assertEqual(ccsc.parse_html_capabilities(GOOD_HTML), CAP_STRING)

    def test_ignores_an_unrelated_pre_code_block(self):
        html = "<pre><code>some other snippet</code></pre>" + GOOD_HTML
        self.assertEqual(ccsc.parse_html_capabilities(html), CAP_STRING)

    def test_missing_block_returns_none(self):
        self.assertIsNone(ccsc.parse_html_capabilities("<html><body>nothing</body></html>"))


class CheckCase(unittest.TestCase):
    def test_good_pair_is_clean(self):
        ok, msg = ccsc.check(
            connect_md_path=self._write(GOOD_MD, "CONNECT.md"),
            connect_html_path=self._write(GOOD_HTML, "connect.html"),
        )
        self.assertTrue(ok, msg)

    def test_drifted_html_is_caught(self):
        drifted_html = GOOD_HTML.replace(
            "Never create, update, or modify anything on any connected account.",
            "Never create or modify anything on any connected account.",
        )
        ok, msg = ccsc.check(
            connect_md_path=self._write(GOOD_MD, "CONNECT.md"),
            connect_html_path=self._write(drifted_html, "connect.html"),
        )
        self.assertFalse(ok)
        self.assertIn("drift found", msg)

    def test_drifted_md_is_caught_the_same_way(self):
        drifted_md = GOOD_MD.replace("issues.", "issues and pull requests.")
        ok, msg = ccsc.check(
            connect_md_path=self._write(drifted_md, "CONNECT.md"),
            connect_html_path=self._write(GOOD_HTML, "connect.html"),
        )
        self.assertFalse(ok)
        self.assertIn("drift found", msg)

    def test_missing_md_fence_is_named_honestly(self):
        ok, msg = ccsc.check(
            connect_md_path=self._write("# nothing here", "CONNECT.md"),
            connect_html_path=self._write(GOOD_HTML, "connect.html"),
        )
        self.assertFalse(ok)
        self.assertIn("no ```text capabilities fence", msg)

    def test_missing_html_block_is_named_honestly(self):
        ok, msg = ccsc.check(
            connect_md_path=self._write(GOOD_MD, "CONNECT.md"),
            connect_html_path=self._write("<html>nothing</html>", "connect.html"),
        )
        self.assertFalse(ok)
        self.assertIn("no <pre><code>", msg)

    def test_missing_md_file_is_named_honestly(self):
        ok, msg = ccsc.check(
            connect_md_path="/nonexistent/CONNECT.md",
            connect_html_path=self._write(GOOD_HTML, "connect.html"),
        )
        self.assertFalse(ok)
        self.assertIn("not found", msg)

    def test_missing_html_file_is_named_honestly(self):
        ok, msg = ccsc.check(
            connect_md_path=self._write(GOOD_MD, "CONNECT.md"),
            connect_html_path="/nonexistent/connect.html",
        )
        self.assertFalse(ok)
        self.assertIn("not found", msg)

    def _write(self, text: str, name: str) -> str:
        import tempfile

        path = os.path.join(tempfile.mkdtemp(), name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path


class RealLiveStateCase(unittest.TestCase):
    """The actual point: today's real CONNECT.md really does match today's
    real connect.html, checked structurally, not by re-asserting the claim."""

    def test_the_real_files_agree(self):
        ok, msg = ccsc.check(REAL_CONNECT_MD, REAL_CONNECT_HTML)
        self.assertTrue(ok, msg)

    def test_the_real_capabilities_string_is_long_and_nonempty(self):
        with open(REAL_CONNECT_MD, encoding="utf-8") as f:
            cap = ccsc.parse_md_capabilities(f.read())
        self.assertIsNotNone(cap)
        self.assertGreater(len(cap), 100)


class CliCase(unittest.TestCase):
    def test_check_on_the_real_files_exits_zero(self):
        self.assertEqual(ccsc.main(["check", REAL_CONNECT_MD, REAL_CONNECT_HTML]), 0)

    def test_check_with_defaults_exits_zero(self):
        self.assertEqual(ccsc.main(["check"]), 0)

    def test_missing_file_exits_nonzero(self):
        self.assertEqual(ccsc.main(["check", "/nonexistent/CONNECT.md"]), 1)

    def test_no_args_exits_with_usage(self):
        self.assertEqual(ccsc.main([]), 2)


if __name__ == "__main__":
    unittest.main()
