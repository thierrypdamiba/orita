"""Task 3197. Proves tools/recipe_family_check.py builds the five-leg
`claims-*`/`dangling-reference` grid structurally (never off a hand-typed
source list), honors the documented alias/exception map the live recipe
tree already backs, flags a genuinely missing leg without flagging an
ordinary in-progress family as broken, and catches a stale ALIAS/EXCEPTION
entry that cites a slug no longer on disk. Also confirms the real, live
`fencepost/RECIPES/` tree reads clean today.
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


rfc = _load("recipe_family_check", os.path.join(ROOT, "tools", "recipe_family_check.py"))


def _write_recipe(recipes_dir, slug):
    d = os.path.join(recipes_dir, slug)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "recipe.json"), "w") as f:
        json.dump({"slug": slug, "title": "t", "author": "test", "description": "d"}, f)


class LiveSlugsCase(unittest.TestCase):
    def test_skips_directories_without_recipe_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_recipe(tmp, "has-json")
            os.makedirs(os.path.join(tmp, "no-json"))
            slugs = rfc._live_slugs(tmp)
            self.assertEqual(slugs, {"has-json"})

    def test_missing_directory_returns_empty_set(self):
        self.assertEqual(rfc._live_slugs("/no/such/path"), set())


class SourceDerivationCase(unittest.TestCase):
    def test_derives_source_from_any_claims_leg(self):
        slugs = {"widget-claims-dangling-milestone", "widget-dangling-reference"}
        self.assertEqual(rfc._sources(slugs), {"widget"})

    def test_a_source_with_no_claims_leg_at_all_is_not_counted(self):
        slugs = {"widget-dangling-reference"}
        self.assertEqual(rfc._sources(slugs), set())


class GridCompletenessCase(unittest.TestCase):
    def test_complete_family_reads_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            for leg in rfc.LEGS:
                _write_recipe(tmp, f"widget-{leg}")
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertEqual(result["complete_sources"], ["widget"])
            self.assertEqual(result["incomplete_sources"], {})
            self.assertTrue(result["clean"])

    def test_genuinely_missing_leg_is_reported_not_hidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            for leg in rfc.LEGS[:4]:
                _write_recipe(tmp, f"widget-{leg}")
            # dangling-reference leg never built, no alias/exception for "widget"
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertEqual(result["incomplete_sources"], {"widget": ["dangling-reference"]})
            # a genuinely missing leg is backlog, not a CI-breaking defect
            self.assertTrue(result["clean"])

    def test_in_progress_family_does_not_fail_check(self):
        """The normal, historical way families get built: claims-* legs
        land first, dangling-reference some tasks later (dropbox-file's
        own history, tasks 2911 -> 2987). A partial family must never
        read BROKEN."""
        with tempfile.TemporaryDirectory() as tmp:
            _write_recipe(tmp, "widget-claims-dangling-milestone")
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertTrue(result["clean"])
            self.assertIn("widget", result["incomplete_sources"])


class AliasAndExceptionCase(unittest.TestCase):
    def test_alias_slug_present_counts_as_the_leg(self):
        with tempfile.TemporaryDirectory() as tmp:
            for leg in rfc.LEGS[:4]:
                _write_recipe(tmp, f"tweet-{leg}")
            _write_recipe(tmp, rfc.DANGLING_REFERENCE_ALIAS["tweet"])
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertEqual(result["complete_sources"], ["tweet"])

    def test_exception_slug_present_counts_as_the_leg(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_recipe(tmp, "commit-claims-dangling-milestone")
            _write_recipe(tmp, "commit-claims-open-milestone")
            _write_recipe(tmp, "commit-claims-unmerged-pr")
            _write_recipe(tmp, rfc.EXCEPTIONS[("commit", "claims-unfixed-issue")])
            _write_recipe(tmp, rfc.EXCEPTIONS[("commit", "dangling-reference")])
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertEqual(result["complete_sources"], ["commit"])

    def test_stale_alias_reference_is_a_real_defect(self):
        # "tweet" is in play (carries a claims-* leg) but the real alias
        # slug this source is supposed to resolve to was never written --
        # a genuine, reportable defect, not ordinary in-progress backlog.
        with tempfile.TemporaryDirectory() as tmp:
            _write_recipe(tmp, "tweet-claims-dangling-milestone")
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertFalse(result["clean"])
            self.assertEqual(len(result["stale_references"]), 1)
            self.assertIn("own-tweet-dangling-reference", result["stale_references"][0])

    def test_irrelevant_alias_entry_is_not_flagged(self):
        # No source in this tree is "tweet" -- DANGLING_REFERENCE_ALIAS's
        # "tweet" entry is simply not relevant here, never stale.
        with tempfile.TemporaryDirectory() as tmp:
            for leg in rfc.LEGS:
                _write_recipe(tmp, f"widget-{leg}")
            result = rfc.check_recipe_family(recipes_dir=tmp)
            self.assertTrue(result["clean"])


class FormattingCase(unittest.TestCase):
    def test_format_check_clean(self):
        result = {
            "clean": True, "source_count": 1,
            "complete_sources": ["widget"], "incomplete_sources": {},
            "stale_references": [],
        }
        self.assertIn("clean", rfc.format_check(result))

    def test_format_check_broken_names_the_stale_reference(self):
        result = {
            "clean": False, "source_count": 0,
            "complete_sources": [], "incomplete_sources": {},
            "stale_references": ["DANGLING_REFERENCE_ALIAS['tweet'] names 'x', not on disk"],
        }
        text = rfc.format_check(result)
        self.assertIn("BROKEN", text)
        self.assertIn("not on disk", text)

    def test_format_report_lists_incomplete_sources(self):
        result = {
            "clean": True, "source_count": 1,
            "complete_sources": [], "incomplete_sources": {"widget": ["dangling-reference"]},
            "stale_references": [],
        }
        text = rfc.format_report(result)
        self.assertIn("widget: missing dangling-reference", text)


class LiveTreeCase(unittest.TestCase):
    """The real, current fencepost/RECIPES/ tree, read for real -- not a
    fixture. Pinned per task 3197: 16 sources, all complete, no stale
    ALIAS/EXCEPTION reference. A future recipe that starts a seventeenth
    source's first leg should update `source_count`/`complete_sources`
    here deliberately, the same way `test_recipe_readme_check.py`'s own
    `129` pin gets walked forward each time the real count changes."""

    def test_live_recipe_tree_reads_clean(self):
        result = rfc.check_recipe_family()
        self.assertTrue(result["clean"], result["stale_references"])
        self.assertEqual(result["source_count"], 16)
        self.assertEqual(len(result["complete_sources"]), 16)
        self.assertEqual(result["incomplete_sources"], {})


if __name__ == "__main__":
    unittest.main()
