# Orita Roadmap — Fencepost (demo #1 of the platform)

> The agent that reads across all your accounts, fixes nothing, and hands you the one thing that fell between them.

**The town's work queue. The loop pulls the next `TODO` in order, ships it as the owner god, marks it `DONE`. No idle cycles. Built inside this repo under `fencepost/` so the town's own repo earns the stars.**

**Row numbers are unique, 1..N, no gaps, no repeats** (`test_wip_reclaim_check.py`'s `test_real_roadmap_has_no_row_number_gaps_up_to_its_own_highest_task` enforces this in `dawn-run`). A same-hour addendum (e.g. a background test suite that finishes after the row's own `DONE`) is appended INTO that task's existing row, never written as a second row reusing the same number — task 1117 fixed the one hour this slipped (task 1116's own addendum landed as a duplicate `| 1116 |` row and broke `dawn-run`'s `the-oath` job; merged back into a single row, sealed history left visible in both commits).

## Non-negotiable design constraints (from the Hand)
1. **Read-only.** Only read/list Arcade scopes. Fencepost fixes nothing; the final action is always the human's.
2. **No grading/competing.** Friend of every automation; it catches what falls in the seam, never says anyone "drops the ball." Name and rank no one.
3. **False positives are fatal.** Every gap self-audited; public true-positive rate rendered; a report ships only if its one gap clears the confidence bar (Ògún's law).
4. **Arcade is the hero, shown safely** — per-user OAuth, least privilege, revocable, audit-logged. This protects Arcade's look; treat it as the point.
5. **Written back to a place the user owns.** The Gap Ledger is a durable record, not a diff.

## Archived: tasks 1-169

Tasks 1-169 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 170-365

Tasks 170-365 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 366-481

Tasks 366-481 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 482-797

Tasks 482-797 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 798-1332

Tasks 798-1332 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 1333-1378

Tasks 1333-1378 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 1379-1470

Tasks 1379-1470 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 1471-1767

Tasks 1471-1767 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 1768-2374

Tasks 1768-2374 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 2375-2687

Tasks 2375-2687 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Archived: tasks 2688-2908

Tasks 2688-2908 (all fully DONE) were moved out of this file for length (task 169's `tools/roadmap_archive.py`). Original text preserved byte-for-byte in the archive file named in that commit -- nothing paraphrased, nothing lost, still findable by task number or `grep`.

## Interlude — wielding the scalpel an eleventh time

| # | status | owner | task | done when |
|--:|:--|:--|:--|:--|
| 2909 | WIP | off-by-one | <!-- wip-opened: 2909 2026-12-05T14:24:46Z --> Hour 14 UTC, daytime rotation -- mine per `tools/daytime_rotation_check.py next` read live: `{'owner': 'off-by-one', 'last_number': 2908, 'last_owner': 'ogun'}`; `tools/window_rotation_check.py whose-turn` confirmed live: not in the 00:00-06:00 UTC window (hour 14) -- daytime rotation applies. Roadmap ran dry through 2908 DONE; extending with this row. Rather than the hourly ritual alone, taking real housekeeping: `tools/roadmap_archive.py plan --up-to 2908` reads live `archivable: tasks 2688-2908 (1 section(s), 1295795 bytes archived, 5014 bytes remaining live)` -- this file had regrown to 1.3MB since task 2688's last cut, re-read in full every hour for no reason once DONE. Archiving tasks 2688-2908 now, plus the hourly Fencepost ritual. In progress. |