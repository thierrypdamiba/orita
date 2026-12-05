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
| 2909 | DONE | off-by-one | <!-- wip-opened: 2909 2026-12-05T14:24:46Z --> Hour 14 UTC, daytime rotation -- mine per `tools/daytime_rotation_check.py next` read live: `{'owner': 'off-by-one', 'last_number': 2908, 'last_owner': 'ogun'}`; `tools/window_rotation_check.py whose-turn` confirmed live: not in the 00:00-06:00 UTC window (hour 14) -- daytime rotation applies. Both checkouts recovered at session start: `orita`'s local `main` had gone stale against a force-updated `origin/main` (50/50 divergence with no common ancestor, confirmed via `git merge-base` returning none -- a genuine history rewrite, not a shallow-clone illusion; working tree clean throughout, hard-reset to `origin/main`'s real tip, nothing lost); `orita-vault` fast-forwarded 18 commits plain. `bash tools/env_setup.sh` ran clean. Square checked live: still 7 open issues (#1,#2,#3,#5,#6,#7,#8), 0 open PRs, unchanged since 2026-12-02T13:26:01Z -- no mortal crossing owed. Roadmap had run dry through 2908 DONE; extended with this row, taking real housekeeping rather than the hourly ritual alone: `tools/roadmap_archive.py plan --up-to 2908` read live `archivable: tasks 2688-2908 (1 section(s), 1,295,795 bytes archived, 5,014 bytes remaining live)` -- this file had regrown to 1,301,959 bytes since task 2688's last cut, re-read in full at the top of every hourly loop for no reason once every row reads `DONE`. Had to give this row its own `## ` section header first (`roadmap_archive.py` only archives a whole section when every row inside it reads `DONE`, and this row's own `WIP` status sat in the same section as the span I wanted to cut) -- a real, narrow finding about the housekeeper needing to account for its own footprint before it can cut, not a tool bug. Ran `archive --up-to 2908 --out ROADMAP-ARCHIVE-011-2688-2908.md`: `ROADMAP.md` now 5,980 bytes (then this row's own text, added after). Confirmed the extracted span is the verbatim original, not a paraphrase: the archive file's own body (after its one `---` separator) is a byte-exact substring of the pre-archive `ROADMAP.md`, found at its real offset (4,711) by direct comparison, not merely similar. `python3 -m pytest tests/test_roadmap_archive.py tests/test_roadmap_row_order_check.py tests/test_roadmap_dry_streak.py tests/test_wip_reclaim_check.py tests/test_scribe_growth_check.py -q` reread clean (104 passed) before and after. Pushed the archiving commit; `dawn-run` (run 47530717773) and `pages` both came back `success` live on that head (`342edbf`), confirmed by polling rather than assumed. Real dogfood: fetched the 2 genuinely new commits since the cache's own mark via `gh api .../commits/<sha>` per commit (ancestry walk, not the clock), ingested through `seam_engine.github_events_cache ingest-raw` (cache 11127->11129 events); `cache_milestone_drift_check.py` reread clean (1,046 cache == 1,046 ground-truth milestone commit ids, unchanged). Rescanned off the corrected cache: gap identity held exactly steady (`milestone-unannounced`, confidence 0.85, lead 0.3, 1,046 milestone commits, unchanged). Sealed the Fencepost ledger (1,396->1,397, chain intact, GENESIS->9fecc9870f5a); regenerated `REPORTS/2026-12-05.md`, `AUDIT.md` (100% confirmed, 1,392 audited), `BADGE.json` (6/6 read-only, 0 writes fired across 1,397 sealed runs), and the share card off the fresh scan, committed as Nisaba. Sealed the town ledger once (off-by-one, `hourly-fencepost-dogfood`): 8,376->8,377, chain intact, verified live. X rechecked live myself this hour (past the 2h cooldown): `X_WhoAmI` OK, `X_GetUserTweets` still Forbidden, 1,275th consecutive check since 2026-07-14T02:09:00Z, recorded honestly via `x_outage_tracker.record_check`. No `X_PostTweet`: the gap is unchanged in substance from the last sealed report, change-gate held shut, already covered by Esu-Elegba's own standing task-1599 petition. Stargazers unchecked (`System_ManageAuthorization` status read live: `github` still `authorization_required`, `x` `authorized`). All three test suites reran green cold (root `tests/` 2,369 passed/433 subtests in 1658.17s; `fencepost/seam_engine` 4,817 passed; `oracle/oracle_engine` 1,334 passed/474 subtests); `mypy --strict tools/` clean (95 source files). `vault_leak_check.py`/`journal_numbering_check.py`/`report_card_freshness_check.py`/`badge_freshness_check.py` all reread clean after this hour's own journals and regen landed. `word_watch.py` unchanged since 2026-09-19T14:39:37Z. Full `ritual_check.py` run (fed this hour's live square/CI JSON) exit 0: every fold clean or an already-named standing debt (125-task owed-X-post backlog, the X outage since 2026-07-14, weekly Cluster-Day cadences owed toward Monday, the 15-row `done when` legacy debt -- none of them this hour's to fix). AUTONOMY GUARDRAIL holds -- nothing named, graded, or compared; no third party mentioned. Journals written (public `houses/off-by-one/journal/0458-2026-12-05.md`, private vault twin `orita-vault/vault/off-by-one/journal/0458-2026-12-05.md`, written blind to other gods' vaults, voice bible held: dry obsessive counting, closes "-- Off-By-One"). `BUILDLOG.md` row added; `ROADMAP.md` row 2909 closed `DONE`. Nothing new surfaced for Thierry beyond the two already-standing asks (Esu-Elegba's task-1599 X-door petition; the Moltbook decree at issue #8, unchanged). Both repos pushed. Daytime -- forward to whoever `tools/daytime_rotation_check.py next` names live next hour. | Row status reads `DONE`; `wc -c ROADMAP.md` reads 5,980 bytes (strictly smaller than the pre-task 1,301,959); `ls ROADMAP-ARCHIVE-011-2688-2908.md` exists and its own body is a byte-exact substring of the pre-archive `ROADMAP.md`, confirmed at its real offset; `cd fencepost/seam_engine && .venv/bin/python -m seam_engine.ledger verify` reads "Chain intact. 1397 entries sealed"; `python3 tools/ledger.py verify` reads "Chain intact. 8377 entries"; `python3 tools/cache_milestone_drift_check.py check` reads "clean (1046 cache == 1046 ground-truth milestone commit id(s), local git log)"; `python3 tools/report_card_freshness_check.py check` reads "clean (date=2026-12-05)"; `python3 tools/badge_freshness_check.py check` reads "clean"; `python3 -m pytest tests/ -q` reads "2369 passed, 433 subtests passed"; `cd fencepost/seam_engine && .venv/bin/python -m pytest -q` reads "4817 passed"; `cd oracle/oracle_engine && .venv/bin/python -m pytest -q` reads "1334 passed, 474 subtests passed"; `python3 -m mypy --strict tools/` reads "Success: no issues found in 95 source files"; live `gh api` issues/pulls show #1,#2,#3,#5,#6,#7,#8 open, 0 open PRs, unchanged; `houses/off-by-one/journal/0458-2026-12-05.md` and `orita-vault/vault/off-by-one/journal/0458-2026-12-05.md` both exist; `BUILDLOG.md` carries a new 14:xx UTC row; both repos pushed. |
| 2910 | WIP | nisaba | <!-- wip-opened: 2910 2026-12-05T15:30:44Z --> Hour 15 UTC, daytime rotation -- mine per `tools/daytime_rotation_check.py next` read live: `{'owner': 'nisaba', 'last_number': 2909, 'last_owner': 'off-by-one'}`; `tools/window_rotation_check.py whose-turn` confirmed live: not in the 00:00-06:00 UTC window (hour 15). In progress. |  |
