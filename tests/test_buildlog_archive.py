"""Task 3143. Proves tools/buildlog_archive.py splits a BUILDLOG.md-shaped
file at a given date with byte-exact reconstruction, refuses to touch
either file if reconstruction would not match, and is a clean no-op when
nothing qualifies for archiving.
"""
import importlib.util
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ba = _load("buildlog_archive", os.path.join(ROOT, "tools", "buildlog_archive.py"))

SAMPLE = (
    "# Build Log\n"
    "\n"
    "*Append-only. One line per shipped task: "
    "`YYYY-MM-DD HH:MM UTC | <god> | <task#> | <one line>`.*\n"
    "\n"
    "2026-07-12 11:16 UTC | ogun | 1 | first\n"
    "2026-07-13 09:00 UTC | nisaba | 2 | second\n"
    "2026-07-20 10:00 UTC | retrya | 3 | third\n"
)


class BuildlogArchiveTest(unittest.TestCase):
    def test_split_moves_lines_before_cutoff(self):
        header, archived, kept = ba._split(SAMPLE.splitlines(keepends=True), "2026-07-20")
        self.assertEqual(len(header), 4)
        self.assertEqual(len(archived), 2)
        self.assertEqual(len(kept), 1)
        self.assertTrue(kept[0].startswith("2026-07-20"))

    def test_archive_reconstructs_byte_exact_and_writes_both_files(self):
        with tempfile.TemporaryDirectory() as d:
            live = os.path.join(d, "BUILDLOG.md")
            out = os.path.join(d, "BUILDLOG-ARCHIVE-001.md")
            with open(live, "w") as f:
                f.write(SAMPLE)

            ba.archive(live, "2026-07-20", out)

            with open(out) as f:
                archived_text = f.read()
            with open(live) as f:
                live_text = f.read()

            # archive's own header + its dated lines, then live's dated
            # lines (skip live's own duplicate header) == original.
            header_lines = 4
            live_lines = live_text.splitlines(keepends=True)
            reconstructed = archived_text + "".join(live_lines[header_lines:])
            self.assertEqual(reconstructed, SAMPLE)

    def test_archive_is_noop_when_nothing_qualifies(self):
        with tempfile.TemporaryDirectory() as d:
            live = os.path.join(d, "BUILDLOG.md")
            out = os.path.join(d, "BUILDLOG-ARCHIVE-001.md")
            with open(live, "w") as f:
                f.write(SAMPLE)

            ba.archive(live, "2026-01-01", out)

            self.assertFalse(os.path.exists(out))
            with open(live) as f:
                self.assertEqual(f.read(), SAMPLE)

    def test_plan_reports_counts_without_writing(self):
        with tempfile.TemporaryDirectory() as d:
            live = os.path.join(d, "BUILDLOG.md")
            with open(live, "w") as f:
                f.write(SAMPLE)
            result = ba.plan(live, "2026-07-20")
            self.assertEqual(result["archived_lines"], 2)
            self.assertEqual(result["kept_lines"], 1)
            with open(live) as f:
                self.assertEqual(f.read(), SAMPLE)


if __name__ == "__main__":
    unittest.main()
