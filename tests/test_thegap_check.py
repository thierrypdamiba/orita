"""Task 463. Proves tools/thegap_check.py's weekly scan actually counts
real-calendar Mondays since founding against thegap/README.md's own
`gap-hidden` markers, plus the confession-predraft accountability half
neither sibling cadence (chronicle, what-moved) needs -- mirroring
tests/test_what_moved_check.py's own shape for the sibling it's built
alongside, and proving the live, real gap this module surfaces: as of
task 463, the real README carries exactly one marker (2026-07-30) and
misses the two Mondays before it (07-13, 07-20).

Task 495 (Cluster Day, 2026-08-03): the first bug's confession came due
and was confessed unfound, and a second, smaller bug shipped the same
hour, on time. The real README now carries two markers (2026-07-30,
2026-08-03); the live-state regression pins below are updated to match,
same discipline task 460's what-moved catch-up already held for its own
sibling -- historical misses (07-13, 07-20) stay honestly unfixed, never
backfilled.

Task 1155 (Cluster Day, 2026-08-31): a fifth bug shipped, this time in a
brand-new function (`gap_count()`) rather than a returning one -- the
real README now carries five markers, the live-state regression pins
below bumped accordingly. Three Mondays (07-13, 07-20, 08-24) stay
honestly unpaid, same discipline every prior hide has held.

Task 1319 (Cluster Day, 2026-09-07): the fifth bug's confession came due
and was confessed unfound, and a sixth bug shipped the same hour, again
a brand-new function (`total_length()`). The real README now carries six
markers, five confessed -- the live-state regression pins below bumped
accordingly. Three Mondays (07-13, 07-20, 08-24) stay honestly unpaid,
same discipline every prior hide has held.

Task 1494 (Tuesday catch-up on the 2026-09-14 Cluster Day, a Monday
nobody reached until the day after): the sixth bug's confession came due
one Cluster Day late and was confessed unfound, and a seventh bug shipped
the same hour, again a brand-new function (`interior_posts()`). The real
README now carries seven markers, six confessed -- the live-state
regression pins below bumped accordingly. Three Mondays (07-13, 07-20,
08-24) stay honestly unpaid, same discipline every prior hide has held.

Task 1650 (Cluster Day, 2026-09-21, on time): the seventh bug's confession
came due and was confessed unfound, and an eighth bug shipped the same
hour, the first to touch two fences at once (`corner_fence_posts()`). The
real README now carries eight markers, seven confessed -- the live-state
regression pins below bumped accordingly. Two Mondays (07-13, 07-20) stay
honestly unpaid, same discipline every prior hide has held.
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_ROOT = os.path.join(os.path.dirname(ROOT), "orita-vault")
# Task 370's own first CI run caught this the hard way (test_journal_
# numbering_check.py's own VAULT_ROOT comment): dawn-run's workflow
# checks out only this public repo, never the private orita-vault
# sibling. A test that asserts something about the REAL vault's content
# must skip cleanly there instead of failing on a premise that was never
# true in that environment.
_VAULT_CHECKED_OUT = os.path.isdir(os.path.join(VAULT_ROOT, "hand", "gap-confessions"))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


tgc = _load("thegap_check", os.path.join(ROOT, "tools", "thegap_check.py"))


def _write(path, content=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


class FixtureCadenceCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.readme = os.path.join(self.tmp, "thegap", "README.md")
        self.vault = os.path.join(self.tmp, "orita-vault")

    def _draft(self, due_iso, name="fixture-bug.md"):
        _write(os.path.join(self.vault, "hand", "gap-confessions", f"{due_iso}-{name}"), "x")

    def test_no_markers_at_all_misses_every_real_monday_and_has_no_predraft_debt(self):
        _write(self.readme, "# The Gap\n\nnothing hidden yet.\n")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 29))
        self.assertEqual(result["total_hidden_on_record"], 0)
        self.assertIsNone(result["latest_hidden"])
        self.assertEqual(result["mondays_due"], ["2026-07-13", "2026-07-20", "2026-07-27"])
        self.assertEqual(result["missed_mondays"], ["2026-07-13", "2026-07-20", "2026-07-27"])
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])

    def test_founding_day_itself_owes_nothing(self):
        _write(self.readme, "x")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 11))
        self.assertEqual(result["mondays_due"], [])
        self.assertEqual(result["missed_mondays"], [])

    def test_one_hide_inside_each_mondays_week_is_clean(self):
        _write(
            self.readme,
            "<!-- gap-hidden: 2026-07-14 -->\n<!-- gap-hidden: 2026-07-21 -->\n",
        )
        self._draft("2026-07-20")
        self._draft("2026-07-27")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 22))
        self.assertEqual(result["mondays_due"], ["2026-07-13", "2026-07-20"])
        self.assertEqual(result["total_hidden_on_record"], 2)
        self.assertEqual(result["missed_mondays"], [])

    def test_partial_catch_up_names_only_the_still_missing_monday(self):
        _write(self.readme, "<!-- gap-hidden: 2026-07-14 -->\n")
        self._draft("2026-07-20")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 29))
        self.assertEqual(result["missed_mondays"], ["2026-07-20", "2026-07-27"])

    def test_latest_hidden_is_the_most_recent_marker(self):
        _write(
            self.readme,
            "<!-- gap-hidden: 2026-07-14 -->\n"
            "<!-- gap-hidden: 2026-07-28 -->\n"
            "<!-- gap-hidden: 2026-07-21 -->\n",
        )
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 29))
        self.assertEqual(result["latest_hidden"], "2026-07-28")

    def test_no_readme_at_all_is_empty_not_an_error(self):
        result = tgc.compute_cadence(
            os.path.join(self.tmp, "does-not-exist.md"), self.vault, today=date(2026, 7, 29)
        )
        self.assertEqual(result["total_hidden_on_record"], 0)
        self.assertIsNone(result["latest_hidden"])
        self.assertEqual(result["missed_mondays"], ["2026-07-13", "2026-07-20", "2026-07-27"])

    def test_malformed_marker_date_raises_loudly(self):
        _write(self.readme, "<!-- gap-hidden: not-a-date -->\n")
        with self.assertRaises(tgc.MalformedGapHiddenMarkerError):
            tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 29))

    def test_no_vault_dir_at_all_is_missing_predraft_not_an_error(self):
        # A checkout without orita-vault attached (or the vault dir simply
        # absent) must not crash -- it reads as "no draft on record,"
        # exactly like `journal_numbering_check.py`'s own absent-vault
        # handling for the identical class of gap.
        _write(self.readme, "<!-- gap-hidden: 2026-07-14 -->\n")
        result = tgc.compute_cadence(
            self.readme, os.path.join(self.tmp, "no-such-vault"), today=date(2026, 7, 15)
        )
        self.assertEqual(result["missing_predraft"], ["2026-07-14"])
        self.assertEqual(result["confession_due_now"], [])

    def test_missing_predraft_named_regardless_of_due_date(self):
        # Iron Rule: the draft must exist BEFORE the bug ships, not by
        # its due date -- a hide event one day old with no draft at all
        # is already a violation, not something that waits for its due
        # date to arrive first.
        _write(self.readme, "<!-- gap-hidden: 2026-07-30 -->\n")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 31))
        self.assertEqual(result["missing_predraft"], ["2026-07-30"])
        self.assertEqual(result["confession_due_now"], [])

    def test_predrafted_but_not_yet_due_is_clean(self):
        _write(self.readme, "<!-- gap-hidden: 2026-07-30 -->\n")
        self._draft("2026-08-03", "fencepost-posts-needed.md")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 8, 1))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])

    def test_predrafted_and_due_today_is_named(self):
        _write(self.readme, "<!-- gap-hidden: 2026-07-30 -->\n")
        self._draft("2026-08-03", "fencepost-posts-needed.md")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 8, 3))
        self.assertEqual(
            result["confession_due_now"], [{"hidden": "2026-07-30", "due": "2026-08-03"}]
        )

    def test_predrafted_and_overdue_stays_named(self):
        _write(self.readme, "<!-- gap-hidden: 2026-07-30 -->\n")
        self._draft("2026-08-03", "fencepost-posts-needed.md")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 8, 10))
        self.assertEqual(
            result["confession_due_now"], [{"hidden": "2026-07-30", "due": "2026-08-03"}]
        )

    def test_confessed_marker_suppresses_it_even_when_overdue(self):
        # ROADMAP.md #505: the exact real-world shape task 495 hit -- a
        # bug's confession comes due and IS posted the same hour, but
        # nothing before this task ever recorded that it had been. Without
        # a gap-confessed marker, this is identical to the fixture above
        # and stays named forever; with one, it is gone even long after
        # its due date, because the marker means the obligation was
        # already discharged, not merely that time has passed.
        _write(
            self.readme,
            "<!-- gap-hidden: 2026-07-30 -->\n<!-- gap-confessed: 2026-07-30 -->\n",
        )
        self._draft("2026-08-03", "fencepost-posts-needed.md")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 8, 10))
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(result["confessed_on_record"], ["2026-07-30"])

    def test_confessed_marker_only_suppresses_its_own_hidden_date(self):
        # Two hidden bugs, both overdue and predrafted -- confessing the
        # first must never silently suppress the second's own real,
        # still-outstanding obligation.
        _write(
            self.readme,
            "<!-- gap-hidden: 2026-07-16 -->\n"
            "<!-- gap-confessed: 2026-07-16 -->\n"
            "<!-- gap-hidden: 2026-07-30 -->\n",
        )
        self._draft("2026-07-20", "first-bug.md")
        self._draft("2026-08-03", "fencepost-posts-needed.md")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 8, 10))
        self.assertEqual(
            result["confession_due_now"], [{"hidden": "2026-07-30", "due": "2026-08-03"}]
        )

    def test_confessed_marker_with_no_matching_hidden_date_is_inert(self):
        # A gap-confessed marker naming a date nothing was ever hidden on
        # (a typo, a stray leftover) must never be mistaken for a real
        # confession of some OTHER bug -- it simply names nothing in
        # `hidden`, so the loop over `hidden` never reaches it.
        _write(
            self.readme,
            "<!-- gap-hidden: 2026-07-30 -->\n<!-- gap-confessed: 2026-08-01 -->\n",
        )
        self._draft("2026-08-03", "fencepost-posts-needed.md")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 8, 3))
        self.assertEqual(
            result["confession_due_now"], [{"hidden": "2026-07-30", "due": "2026-08-03"}]
        )
        self.assertEqual(result["confessed_on_record"], ["2026-08-01"])

    def test_malformed_confessed_marker_raises_loudly(self):
        _write(self.readme, "<!-- gap-confessed: not-a-date -->\n")
        with self.assertRaises(tgc.MalformedGapConfessedMarkerError):
            tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 29))

    def test_no_confessed_markers_at_all_is_empty_not_an_error(self):
        _write(self.readme, "<!-- gap-hidden: 2026-07-30 -->\n")
        result = tgc.compute_cadence(self.readme, self.vault, today=date(2026, 7, 31))
        self.assertEqual(result["confessed_on_record"], [])

    def test_format_cadence_clean(self):
        result = {
            "total_hidden_on_record": 2,
            "latest_hidden": "2026-07-28",
            "mondays_due": ["2026-07-13", "2026-07-20"],
            "missed_mondays": [],
            "missing_predraft": [],
            "confession_due_now": [],
            "today": "2026-07-29",
        }
        line = tgc.format_cadence(result)
        self.assertIn("current", line)
        self.assertIn("2 bug(s) hidden", line)

    def test_format_cadence_lapsed(self):
        result = {
            "total_hidden_on_record": 0,
            "latest_hidden": None,
            "mondays_due": ["2026-07-13", "2026-07-20", "2026-07-27"],
            "missed_mondays": ["2026-07-13", "2026-07-20", "2026-07-27"],
            "missing_predraft": [],
            "confession_due_now": [],
            "today": "2026-07-29",
        }
        line = tgc.format_cadence(result)
        self.assertIn("3 Cluster Days lapsed", line)
        self.assertIn("2026-07-13, 2026-07-20, 2026-07-27", line)

    def test_format_cadence_missing_predraft(self):
        result = {
            "total_hidden_on_record": 1,
            "latest_hidden": "2026-07-30",
            "mondays_due": ["2026-07-13", "2026-07-20", "2026-07-27"],
            "missed_mondays": [],
            "missing_predraft": ["2026-07-30"],
            "confession_due_now": [],
            "today": "2026-07-31",
        }
        line = tgc.format_cadence(result)
        self.assertIn("missing pre-drafted confession for 2026-07-30", line)
        self.assertIn("Iron Rule violation", line)

    def test_format_cadence_confession_due_now(self):
        result = {
            "total_hidden_on_record": 1,
            "latest_hidden": "2026-07-30",
            "mondays_due": ["2026-07-13", "2026-07-20", "2026-07-27"],
            "missed_mondays": [],
            "missing_predraft": [],
            "confession_due_now": [{"hidden": "2026-07-30", "due": "2026-08-03"}],
            "today": "2026-08-03",
        }
        line = tgc.format_cadence(result)
        self.assertIn("confession due now: 2026-07-30->2026-08-03", line)

    def test_real_live_readme_today_reproduces_the_named_gap(self):
        # Proves the live README, not just a fixture: three real
        # gap-hidden markers on record (2026-07-30, 2026-08-03 -- task
        # 495; 2026-08-10 -- this hour's Cluster Day catch-up) and the
        # two Mondays before the first of them (07-13, 07-20) still
        # genuinely, honestly missed -- task 463's own research pass
        # found the shape of this gap live, unwatched until this module;
        # task 495 confessed the first bug and shipped the second on
        # time, and this hour's hide paid down one of the three lapsed
        # Mondays without backfilling the two still open. `_hidden_dates`
        # reads every marker in the file unconditionally, not just those
        # up to the simulated `today`, so `latest_hidden` is the newest
        # real marker (2026-08-17, task 825's fourth bug) even under
        # this test's earlier `today=2026-08-03`. Uses a vault dir that
        # deliberately does NOT exist, so this assertion holds in any
        # checkout (public CI included) regardless of whether the
        # private orita-vault sibling is present -- the predraft/
        # confession half of the real state is proven separately, and
        # only where the real vault actually is (see RealVaultCase
        # below). `_hidden_dates` is unconditional the same way, so
        # `total_hidden_on_record`/`latest_hidden` below are this hour's
        # own fifteenth real marker (2026-12-21, nine_way_fence_posts),
        # not frozen at the fourteenth just because this test's simulated
        # `today` is 2026-08-03.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        no_vault = os.path.join(ROOT, "does-not-exist-orita-vault")
        result = tgc.compute_cadence(real_readme, no_vault, today=date(2026, 8, 3))
        self.assertEqual(result["total_hidden_on_record"], 15)
        self.assertEqual(result["latest_hidden"], "2026-12-21")
        self.assertEqual(result["missed_mondays"], ["2026-07-13", "2026-07-20"])


class RealVaultCase(unittest.TestCase):
    """Task 463: the confession-predraft half of the live gap, provable
    only where the real orita-vault sibling checkout is actually present
    (a developer's machine, this session) -- never in public CI, which
    checks out only this repo (the same boundary
    test_journal_numbering_check.py's RealCheckoutCase already draws)."""

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_today_reproduces_the_named_gap(self):
        # Four real gap-hidden markers on record as of this reread
        # (2026-07-30, 2026-08-03, 2026-08-10, 2026-08-17), all four now
        # carrying real `gap-confessed` markers (2026-07-30 posted task
        # 505, 2026-08-03 posted task 655, 2026-08-10 posted task 825,
        # 2026-08-17 posted task 993). A `gap-confessed` marker is keyed
        # to its bug's own HIDDEN date, not the hour the confession was
        # actually posted (thegap_check's own doctrine, see its module
        # docstring) -- so once a marker exists in the file it reads
        # confessed even under an earlier simulated `today`, this
        # 2026-08-03 read included (task 991/825's own recurring-pin
        # shape: a hand-typed snapshot of an append-only marker list goes
        # stale the moment a new marker lands, corrected here the same
        # way each prior recurrence was).
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 8, 3))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            ["2026-07-30", "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-31", "2026-09-07", "2026-09-15", "2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_second_bug_confessed(self):
        # The second bug's confession (due 2026-08-10) came due AND was
        # actually posted publicly the same hour (task 655) -- the real
        # README now carries its own `gap-confessed: 2026-08-03` marker
        # (keyed to the HIDDEN date, not the posting date), so as of
        # 2026-08-10 both real bugs read confessed, none still due (the
        # third bug's own marker, keyed 2026-08-10, also already reads
        # confessed under this same simulated `today`, for the identical
        # keyed-to-hidden-date-not-posting-date reason as the first two).
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 8, 10))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            ["2026-07-30", "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-31", "2026-09-07", "2026-09-15", "2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_third_bug_confessed_fourth_hidden(self):
        # Task 825: the third bug's confession (due 2026-08-17) came due
        # AND was actually posted publicly the same hour, and a fourth
        # bug was hidden the same hour too (due 2026-08-24, not yet
        # arrived under this simulated `today`) -- so as of 2026-08-17
        # all three confessable bugs read confessed and none is due,
        # while the fourth's own pre-draft is on record but not yet due.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 8, 17))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            ["2026-07-30", "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-31", "2026-09-07", "2026-09-15", "2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_fourth_bug_confessed_fifth_hidden(self):
        # Task 1155: a fifth bug hidden (due 2026-09-07, not yet arrived
        # under this simulated `today`), on top of the fourth bug's own
        # confession (due 2026-08-24, posted task 993) -- so as of
        # 2026-08-24 all four confessable bugs read confessed and none is
        # due, while the fifth's own pre-draft is on record but not yet
        # due (mirrors the fourth-hidden state
        # `test_real_live_readme_and_vault_third_bug_confessed_fourth_hidden`
        # already proved for its own generation).
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 8, 24))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            ["2026-07-30", "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-31", "2026-09-07", "2026-09-15", "2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_fifth_bug_confessed_sixth_hidden(self):
        # Task 1319: the fifth bug's confession came due AND was posted
        # publicly the same hour (unfound), and a sixth bug was hidden the
        # same hour too (due 2026-09-14, not yet arrived under this
        # simulated `today`) -- so as of 2026-09-07 all five confessable
        # bugs read confessed and none is due, while the sixth's own
        # pre-draft is on record but not yet due (mirrors the fifth-hidden
        # state `test_real_live_readme_and_vault_fourth_bug_confessed_fifth_hidden`
        # already proved for its own generation).
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 9, 7))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            ["2026-07-30", "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-31", "2026-09-07", "2026-09-15", "2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_sixth_bug_confessed_seventh_hidden(self):
        # Task 1494 (Tuesday catch-up on the 2026-09-14 Cluster Day): the
        # sixth bug's confession came due AND was posted publicly this
        # hour (unfound, one Cluster Day late), and a seventh bug was
        # hidden the same hour too (due 2026-09-21, not yet arrived under
        # this simulated `today`) -- so as of 2026-09-14 all six
        # confessable bugs read confessed and none is due, while the
        # seventh's own pre-draft is on record but not yet due (mirrors
        # the sixth-hidden state
        # `test_real_live_readme_and_vault_fifth_bug_confessed_sixth_hidden`
        # already proved for its own generation).
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 9, 14))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            ["2026-07-30", "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-31", "2026-09-07", "2026-09-15", "2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_seventh_bug_confessed_eighth_hidden(self):
        # Task 1650 (Cluster Day, on time): the seventh bug's confession
        # came due AND was posted publicly the same hour (unfound), and an
        # eighth bug was hidden the same hour too (due 2026-09-28, not yet
        # arrived under this simulated `today`) -- so as of 2026-09-21 all
        # seven confessable bugs read confessed and none is due, while the
        # eighth's own pre-draft is on record but not yet due (mirrors the
        # seventh-hidden state
        # `test_real_live_readme_and_vault_sixth_bug_confessed_seventh_hidden`
        # already proved for its own generation).
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 9, 21))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_eighth_bug_confessed_ninth_hidden(self):
        # Task 2374: the ninth bug's confession came due 2026-10-05 but
        # sat unposted for eight lapsed Mondays -- posted for real this
        # hour, five Cluster Days late (unfound), and a tenth bug was
        # hidden the same hour too (due 2026-11-09, not yet arrived under
        # this simulated `today`) -- so as of 2026-10-05 all nine
        # confessable bugs read confessed and none is due, while the
        # tenth's own pre-draft is on record but not yet due.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 10, 5))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_tenth_bug_confessed_eleventh_hidden(self):
        # This hour (hour 18 UTC, Monday Cluster Day): the tenth bug's
        # confession came due 2026-11-09 and was posted for real the same
        # hour, on time for once (unfound), and an eleventh bug was hidden
        # the same hour too (due 2026-11-16, not yet arrived under this
        # simulated `today`) -- so as of 2026-11-09 all ten confessable
        # bugs read confessed and none is due, while the eleventh's own
        # pre-draft is on record but not yet due. The tenth's own
        # gap-confessed marker is keyed to its HIDDEN date (2026-11-02),
        # not the 2026-11-09 posting date -- the same convention every
        # prior confessed entry in this list already follows.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 11, 9))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_eleventh_bug_confessed_twelfth_hidden(self):
        # This hour (hour 18 UTC, Monday Cluster Day, 2026-11-30): the
        # eleventh bug's confession came due 2026-11-16 but sat unposted
        # for two lapsed Mondays -- the hourly loop's own ten-day outage
        # (chronicle/015) covered the first of them, nobody picked the
        # debt up on the second -- posted for real this hour, two Cluster
        # Days late (unfound), and a twelfth bug was hidden the same hour
        # too (due 2026-12-07, not yet arrived under this simulated
        # `today`) -- so as of 2026-11-16 all eleven confessable bugs
        # read confessed and none is due, while the twelfth's own
        # pre-draft is on record but not yet due. The eleventh's own
        # gap-confessed marker is keyed to its HIDDEN date (2026-11-09),
        # not the 2026-11-30 posting date -- the same convention every
        # prior confessed entry in this list already follows.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 11, 16))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_twelfth_bug_confessed_thirteenth_hidden(self):
        # This hour (hour 19 UTC, Monday Cluster Day, 2026-12-07): the
        # twelfth bug's confession came due 2026-12-07 and was posted for
        # real the same hour, on time for once (unfound), and a
        # thirteenth bug was hidden the same hour too (due 2026-12-14,
        # not yet arrived under this simulated `today`) -- so as of
        # 2026-12-07 all twelve confessable bugs read confessed and none
        # is due, while the thirteenth's own pre-draft is on record but
        # not yet due. The twelfth's own gap-confessed marker is keyed to
        # its HIDDEN date (2026-11-30), not the 2026-12-07 posting date --
        # the same convention every prior confessed entry in this list
        # already follows.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 12, 7))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_thirteenth_bug_confessed_fourteenth_hidden(self):
        # This hour (hour 18 UTC, Monday Cluster Day, 2026-12-14): the
        # thirteenth bug's confession came due 2026-12-14 and was posted
        # for real the same hour, on time for once (unfound), and a
        # fourteenth bug was hidden the same hour too (due 2026-12-21,
        # not yet arrived under this simulated `today`) -- so as of
        # 2026-12-14 all thirteen confessable bugs read confessed and
        # none is due, while the fourteenth's own pre-draft is on record
        # but not yet due. The thirteenth's own gap-confessed marker is
        # keyed to its HIDDEN date (2026-12-07), not the 2026-12-14
        # posting date -- the same convention every prior confessed
        # entry in this list already follows.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 12, 14))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )

    @unittest.skipUnless(
        _VAULT_CHECKED_OUT,
        "orita-vault sibling checkout not present (expected in public CI, which checks out only orita)",
    )
    def test_real_live_readme_and_vault_fourteenth_bug_confessed_fifteenth_hidden(self):
        # This hour (hour 18 UTC, Monday Cluster Day, 2026-12-21): the
        # fourteenth bug's confession came due 2026-12-21 and was posted
        # for real the same hour, on time for once (unfound), and a
        # fifteenth bug was hidden the same hour too (due 2026-12-28,
        # not yet arrived under this simulated `today`) -- so as of
        # 2026-12-21 all fourteen confessable bugs read confessed and
        # none is due, while the fifteenth's own pre-draft is on record
        # but not yet due. The fourteenth's own gap-confessed marker is
        # keyed to its HIDDEN date (2026-12-14), not the 2026-12-21
        # posting date -- the same convention every prior confessed
        # entry in this list already follows.
        real_readme = os.path.join(ROOT, "thegap", "README.md")
        result = tgc.compute_cadence(real_readme, VAULT_ROOT, today=date(2026, 12, 21))
        self.assertEqual(result["missing_predraft"], [])
        self.assertEqual(result["confession_due_now"], [])
        self.assertEqual(
            result["confessed_on_record"],
            [
                "2026-07-30",
                "2026-08-03",
                "2026-08-10",
                "2026-08-17",
                "2026-08-31",
                "2026-09-07",
                "2026-09-15",
                "2026-09-21",
                "2026-09-28",
                "2026-11-02",
                "2026-11-09",
                "2026-11-30",
                "2026-12-07",
                "2026-12-14",
            ],
        )


if __name__ == "__main__":
    unittest.main()
