#!/usr/bin/env python3
"""Task 121. Off-By-One counts the tool that counts everything else.

`tools/ritual_check.py` hand-wires 95 `check_*` functions into one hourly
block: each is called inside `run_ritual_check`, its result assigned to a
dict key, and that key printed as a line in `format_ritual_check`. Three
separate places a single typo or a forgotten wire-up can silently drop a
check from the hourly block -- no traceback, no error, just a missing line
nobody's reading closely enough to notice is gone. Task 118 found exactly
this shape of drift in a README's tool count; tasks 98-106 built running
checks for five design constraints that could each go stale the same way.
The one tool every hour actually depends on had never once checked its own
wiring.

This module reads `tools/ritual_check.py`'s own source with `ast` -- no
import, no execution of the module under audit, so a check with a real bug
in its body can't crash the check that's supposed to catch it being
unwired. It proves, for every top-level `check_*` function:

1. it is actually CALLED somewhere inside `run_ritual_check`'s body
   (`missing_from_run` otherwise -- defined but never wired in);
2. the variable it's assigned to actually appears as a VALUE in
   `run_ritual_check`'s own returned dict literal (`missing_from_dict`
   otherwise -- called, but its result never makes it out);
3. the dict key it lands under is actually REFERENCED (`result["key"]`)
   somewhere inside `format_ritual_check` (`missing_from_format`
   otherwise -- wired and returned, but silently never printed).

Two dict keys are structurally exempt from rule 3: `now` (an echoed
timestamp, not a check result) and `broken` (the aggregate exit-code flag
read by `__main__`, not a printed line of its own -- every check that
contributes to it already prints its own status line).

**CORRECTED:** the "32" above was "27" from the day this module shipped
(task 121) until a later pass caught it -- five more `check_*` functions
(including this module's own `check_ritual_completeness` fold-in and, most
recently, task 145's `check_toolkits_in_use`) were added to
`tools/ritual_check.py` afterward without this docstring's own count ever
being revisited, the same "true when written, never rechecked against the
thing it describes" shape this module exists to catch in its subject.
`claimed_check_count()` below extracts this claim from the live docstring
text (never a second hand-typed copy), so `tests/test_ritual_completeness_check.py`
can cross-check it against the real count and a future addition can't let
this number go stale silently again. **Updated to 33** the same hour task
168's `check_scribe_growth` was wired in -- the first real test of whether
that promise holds. **Updated to 35** the same hour task 397's
`check_duplicate_regex` was wired in (34 was never itself narrated here,
just typed straight into the count by whichever prior task moved it last
along). **Updated to 36** the same hour task 407's `check_strategy_targets`
was wired in -- task 159 had built and tested `strategy_targets_check.py`
248 tasks earlier but never called it from `run_ritual_check`, and this
very module's own audit never caught the gap because it only ever reads
`check_*` functions already defined inside `ritual_check.py`'s own source,
never the separate tool files under `tools/` that a future wiring pass
might still be missing entirely
-- caught in passing while updating this one, not chased further).
**Updated to 37** the same hour task 408's `check_network_boundary` was
wired in -- tasks 163/164 had built and proved `network_boundary_check.py`
live but never called it from `run_ritual_check` either, the exact blind
spot task 407's note above named and left open, found here by directly
grepping every `tools/*.py` basename against `ritual_check.py`'s own
source rather than waiting for this module's audit to widen its own
reach. Task 409 closed that exact gap: `find_unwired_tool_files()` below
now performs that same basename grep as a live, running check (folded
into `compute_ritual_completeness()`'s own result as `unwired_tool_files`)
instead of a manual sweep someone has to remember to re-run by hand every
time a new tool file lands -- a file under `tools/` that is neither
referenced anywhere in `ritual_check.py`'s source nor named in
`EXEMPT_TOOL_FILES` (with a reason) now fails this check the same hour it
is added, rather than sitting unwired for months the way
`network_boundary_check.py` and `strategy_targets_check.py` both did.
**Updated to 38** the same hour task 410's `check_strategy_true_positive`
was wired in -- task 161 had built and proved `fencepost/seam_engine/src/
seam_engine/strategy_audit_target.py` live against STRATEGY.md's "Gap
true-positive rate" row 249 tasks earlier but never called it from
`run_ritual_check` either. `find_unwired_tool_files()`'s own basename grep
(task 409, just above) never would have caught this one regardless --
it only ever scans `tools/*.py`, never `fencepost/seam_engine/src/
seam_engine/*.py`, so this exact blind spot survives this module's own
audit even now; found by hand, the same way task 408 was, not by any
running check.

**Task 411** closes the gap task 410's own note left open, the same way
task 409 closed the equivalent `tools/*.py` gap for tasks 407/408:
`find_unwired_strategy_audit_modules()` below now scans
`fencepost/seam_engine/src/seam_engine/*.py` for real, live
STRATEGY.md-vs-code cross-check modules -- not by grepping for the string
"STRATEGY.md" (seven files in that directory quote it in prose:
`audit.py`, `closing_keywords.py`, `consent.py`, `draftback.py`,
`report.py`, `streak.py`, plus `strategy_audit_target.py` itself -- a
prose citation is not a live parse), but by the one precise, structural
signal the two real instances of this shape share and nothing else does:
a top-level module constant literally named `STRATEGY_MD` (`strategy_
audit_target.py` here, and `tools/strategy_targets_check.py`, task 159 --
already covered by `find_unwired_tool_files` since it lives in `tools/`).
A module holding that constant and never referenced anywhere in
`ritual_check.py`'s own source is exactly the shape that let
`strategy_audit_target.py` sit unwired for 249 tasks -- now a running
check instead of something found by hand every time. `compute_
ritual_completeness()` folds its result in as `unwired_strategy_audit_
modules`, the same class `unwired_tool_files` already holds.

**Updated to 39** the same hour task 412's `check_connected_users` was
wired in -- `tools/connected_users_check.py` (task 412, built to the
same shape task 145's `toolkits_in_use_check.py` already proved) cross-
checks `records/metrics.jsonl`'s `connected_users_oauth` field against
`consent_grant_log.real_distinct_human_count()`, the sibling ground-
truth field `toolkits_in_use_check.py`'s own docstring named ("both
real, both honestly 0/2 since founding" -- `shared_reports_check.py`
line 7) but for which no running cross-check had ever actually been
wired. `find_unwired_tool_files()` (task 409) already covers this file
going forward, since it lives in `tools/`.

**Updated to 40** the same hour task 413's `check_gap_true_positive_rate`
was wired in -- `tools/gap_true_positive_check.py` (task 413, the same
shape tasks 145/412 already proved) cross-checks `records/metrics.jsonl`'s
`gap_true_positive_rate` field against `seam_engine.audit.audit_ledger()`'s
real, live tally. Ogun's own highest-stakes leading metric ("false-positive
gaps... erode the read-trust the whole product rests on") had a sibling
check (task 410's `check_strategy_true_positive`) for the STRATEGY.md
TARGET, but nothing ever read the hand-recorded rate itself back against
the same live Ledger. `find_unwired_tool_files()` (task 409) already
covers this file going forward, since it lives in `tools/`.

**Updated to 43** the same hour task 420's `check_github_stars` was
wired in -- `tools/github_stars_check.py` (task 420) cross-checks
`records/metrics.jsonl`'s `github_stars` field against the last recorded
live `Github_CountStargazers` read. STRATEGY.md's own explicit numeric
metric row ("GitHub stars | lagging | 1,000 (Star Covenant, unbegged) |
off-by-one") was the one sibling among `distinct_toolkits_in_use` (145)/
`connected_users_oauth` (412)/`gap_true_positive_rate` (413)/
`reports_shipped_today` (415)/`tasks_shipped_today` (416) that whole
campaign never touched. `find_unwired_tool_files()` (task 409) already
covers this file going forward, since it lives in `tools/`.

**Updated to 42** the same hour task 416's `check_tasks_shipped` was
wired in -- the last of the four sibling metrics.jsonl fields task 415
found and left open now has a live cross-check too. **Updated to 41** the
same hour task 415's `check_report_shipped` was
wired in -- `tools/report_shipped_check.py` (task 415, the same shape
tasks 145/412/413 already proved) cross-checks `records/metrics.jsonl`'s
`reports_shipped_today` field against `fencepost/REPORTS/<claimed
date>.md`'s own real existence on disk. Off-By-One's own STRATEGY.md row
("Daily Fencepost Report shipped (town dogfood)") had sat as the last of
four sibling metrics.jsonl fields with no live cross-check, closed here
by the god whose row it actually is. `find_unwired_tool_files()` (task
409) already covers this file going forward, since it lives in `tools/`.

**Updated to 47** the same hour task 434's `check_escape_sequences` was
wired in -- `tools/escape_sequence_check.py` (task 434) compiles every
tracked `.py` file and flags any real "invalid escape sequence"
`DeprecationWarning`, the class of bug found live this same hour pinned
to `tools/roadmap_archive.py:2`. `find_unwired_tool_files()` (task 409)
already covers this file going forward, since it lives in `tools/`.

**Updated to 48** the same hour task 449's `check_what_moved_cadence` was
wired in -- `tools/what_moved_check.py` (task 449) closes Zashiki's own
half of the weekly Cluster Day ritual that `check_cluster_day_cadence`
(task 387/406) left un-sensed: whether `docs/what-moved.html` actually
gets updated "one day in arrears" each Monday. It never has, past the
page's own founding-day placeholder -- a genuine lapse, surfaced honestly
rather than silently absorbed. `find_unwired_tool_files()` (task 409)
already covers this file going forward, since it lives in `tools/`.

**Updated to 50** the same hour task 463's `check_thegap_cadence` was
wired in -- `tools/thegap_check.py` (task 463) closes the third and
last leg of the weekly Cluster Day ritual, Off-By-One's own `/thegap/`
Gap-bug hide/confess cadence, which `check_what_moved_cadence`'s own
docstring had already named as missing and left open for whichever hour
picked it up next. `find_unwired_tool_files()` (task 409) already
covers this file going forward, since it lives in `tools/`.

**Updated to 51** the same hour task 464's `check_gateway_toolset` was
wired in (a re-check record for `fencepost/SCOPES.md`'s live Gmail/
Calendar tool-exposure claim) -- this docstring's own leading count went
un-narrated the hour it happened, corrected here rather than left silent.

**Updated to 52** the same hour task 465's `check_nyx_traffic_cadence`
was wired in -- `tools/nyx_traffic_check.py` (task 465) closes the
fourth leg of the weekly Cluster Day ritual, Nyx's own weekly traffic
report, which `cluster_day_check.py`'s own docstring had named from the
start (alongside Ananse's chronicle, Zashiki's what-moved page, and
Off-By-One's thegap doctrine) but nothing had ever built a sensor for.
`find_unwired_tool_files()` (task 409) already covers this file going
forward, since it lives in `tools/`.

**Updated to 53** the same hour task 473's `check_house_links` was wired
in -- task 472 widened `site_link_check.py` to a `houses/`-aware
`require_index=False` mode but left the `ritual_check.py` wire-up as
named, real, left-open future work rather than ship it half-built (a
naive widening would have cried wolf on 26 already-working GitHub
folder links plus a journal entry quoting broken-link syntax as prose).
Task 473 fixed both false-positive classes in `site_link_check.py`
itself first, confirmed `find_violations("houses", require_index=False)`
reads clean, then did the actual three-place wire-up this file audits.

**Updated to 54** the same hour task 477's `check_good_first_issues` was
wired in -- CHARTER.md Appendix B names "good-first-issues stocked" as
Ogun's job, alongside "links unbroken" and "badge green" (both already
checked here); a live read found the `good first issue` label had never
once been attached to a real issue, the same "named in the Charter,
never turned into a check" shape task 423 already closed for its own
sibling clause.

**Updated to 55** the same hour task 483's `check_fencepost_links` was
wired in -- the third sibling of `check_site_links`/`check_house_links`,
pointed at `fencepost/` itself (GitHub-browsed, same `require_index=
False` rule as `houses/`), never checked before. Its first live run
found a real break: `fencepost/README.md`'s own badge-explainer link to
`seam_engine/badge.py` was missing the `src/` layout segment the file
actually lives under.

**Updated to 56** the same hour task 506's `check_issue_template_links`
was wired in -- the fourth sibling, pointed at `.github/ISSUE_TEMPLATE/`
itself (GitHub-browsed, same `require_index=False` rule as `houses/`/
`fencepost/`), Esu-Elegba's own claimed edge of the repo and never
checked before by any of this file's three existing siblings nor by
anything else in the tree. Its first live run found the tree already
clean -- no broken link to fix -- but four of the five templates
(`crossing.md`, `decree-proposal.md`, `fork-my-own-society.md`,
`gap-report.md`) had carried zero test coverage of any kind until this
hour, the fifth (`point-fencepost.md`) having only ever had its scope
TABLE doctrine-checked (`test_consent_doctrine.py`, task 136), never its
two markdown links' actual resolution on disk.

**Updated to 57** the same hour task 521's `check_hand_links` was wired
in -- the fifth sibling, pointed at `HAND/` itself (GitHub-browsed, same
`require_index=False` rule as `houses/`/`fencepost/`/`.github/
ISSUE_TEMPLATE/`), the Hand's own public record (verdicts, the petition
queue, register-notes) and never checked before by any of this file's
four existing siblings nor by anything else in the tree. Its first live
run found the tree already clean -- no broken link to fix -- the same
"clean but never checked" shape each of the four prior siblings closed
for its own directory in turn. Shipped by Kothar-wa-Khasis on an
overdue-rotation pick (his last turn was task 322), not his own claimed
remit (The Wall covers the Pages site, not the Hand's record) -- the gap
was real regardless of whose name was next in line.

**Updated to 58** the same hour task 524's `check_chronicle_links` was
wired in -- the sixth sibling, pointed at `chronicle/` itself
(GitHub-browsed, same `require_index=False` rule every prior sibling but
`check_site_links` itself already shares), my own episode ledger and
never checked before by any of this file's five existing siblings nor by
anything else in the tree. Its first live run found the tree already
clean -- no broken link to fix -- the same "clean but never checked"
shape each of the five prior siblings closed for its own directory in
turn. Shipped by Kwaku-Ananse on an overdue-rotation pick (my last turn
was task 500) -- the surface is genuinely mine this time: an episode
renamed or a link typo in my own README is exactly the kind of thing a
chronicler should be first to catch.

**Updated to 59** the same hour task 545's `check_chronicle_readme` was
wired in -- a forward-only link scan (`check_chronicle_links`, task 524,
the entry directly above) proves every link IN `chronicle/README.md`
resolves, but never asks whether every real numbered episode ON DISK has
a link pointing at it. Those are two different claims, the same
distinction `recipe_readme_check.py` (task 426) already drew for
`fencepost/README.md`. Its first live run found the reverse direction
was NOT clean: `chronicle/003-right-on-time.md` (task 500, 2026-08-03)
had sat unlisted in the README's own Episodes table of contents the
whole time, structurally invisible to a forward-only scan. Fixed in the
same commit. Found by Nyx, inside the 00:00-06:00 UTC window that is
hers and the child's alone -- a cross-cutting correctness gap, open to
any god per the charter, not Kwaku-Ananse's own remit this time.

**Updated to 60** the same hour task 547's `check_proclamation_count`
was wired in -- an Explore agent hunting the same class of gap found
`HAND/README.md`'s own "There has been one." naming the Hand's
unpetitioned proclamations, stale since only the first
(`0001-the-seal.md`) existed; two more (`0002-eyes-and-a-brush.md`,
`0003-the-gauntlet.md`) had since landed with nothing ever re-reading
the sentence against the directory it describes. Fixed by Kothar-wa-
Khasis in the same commit.

**Updated to 62** the same hour task 554's `check_site_recipe_readme`
was wired in -- `recipe_readme_check.py` (task 426) had already closed
the reverse-direction gap (does every LINK still point at a real
recipe?) for `fencepost/README.md`, but `docs/fencepost/index.html` --
the Wall, kothar-wa-khasis's own remit per STRATEGY.md's Team table, the
one page a real stranger actually lands on -- carries the identical
hand-written recipe catalog and had never been given the same reverse
check. Confirmed live before writing the fix: temporarily removing
`fencepost/RECIPES/stale-branch-no-pr/` correctly flipped `recipe_
readme_check.py` to BROKEN for `fencepost/README.md`, while `site_link_
check.py` (the site's recipe links are absolute `https://github.com/...`
URLs, out of that check's local-filesystem-only scope by design) and
`tests/test_fencepost_site_recipes.py` (forward-only substring match)
both stayed clean throughout -- the Wall's own public recipe catalog
could carry a dead link to a removed recipe with nothing, running or
in the test suite, ever noticing. `site_recipe_check.py` closes it the
same structural way its sibling does, cross-checking the site's own
`<a href="https://github.com/.../fencepost/RECIPES/<slug>">` links
against `seam_engine.recipes.discover_recipes()` in both directions.

**Updated to 63** the same hour task 571's `check_recipe_commands` was
wired in -- `check_recipe_readme`/`check_site_recipe_readme` (tasks
426/554) already prove every recipe's own LINK stays honest; neither, nor
any test in the suite, had ever proved the recipe's own documented
COMMAND still runs. `recipe_command_check.py` actually executes each
recipe README's literal "Run it yourself" block live and checks it exits
0 and returns the shape its own `run_recipe_scan` promises -- the
"documented, not verified" gap closed for the text of a link, now closed
for the executable copy-paste instruction sitting right below it.

**Updated to 64** the same hour task 669's `check_gateway_toolset_freshness`
was wired in -- the sibling `check_gateway_toolset` (task 464) only ever
runs, and only ever prints, when a caller passes a live
`gateway_toolset_state`; a session that skipped the flag left no trace at
all, so `fencepost/SCOPES.md`'s v0.2-gate claim sat unverified for nine
real days with nothing surfacing it. `check_gateway_toolset_freshness` is
unconditional (no live state required, runs on a bare `run_ritual_check()`
too) and reports elapsed time since the log's own last real check, closing
the exact "true when written, never rechecked" gap this module's own
docstring already names as its reason for existing.

**Updated to 65** the same hour task 671's `check_duplicate_function` was
wired in -- this paragraph itself was the one piece of that task's own
wiring that never got typed, the headline count above moved 64 to 65
correctly but the narrative chain stopped at 64, an omission this
checker's own subject exists to catch and its own author's docstring
still managed once. **Updated to 66** the same hour task 673's
`check_tithe` was wired in -- Retrya's own domain, never before a
standing check: every hand-typed "Tithe (roll N)" claim in `BUILDLOG.md`
now gets checked against the 0.03 floor `test_the_tithe` itself enforces,
the same "a claim I didn't watch fail is a claim I don't believe" shape
her own 2026-08-10 public journal names, turned into code instead of a
recurring hand-check. **Updated to 67** the same hour task 679's
`check_report_accuracy` was wired in -- Esu-Elegba's own find:
`check_report_freshness` had only ever confirmed today's Report FILE
exists, never that the number sealed inside it still matched what a
fresh live scan would say, and a real drift (a stale "116" sitting where
a fresh scan already read 111/112) had gone unnoticed for hours because
every prior check only compared the gap's slug and confidence, never the
actual count. **Updated to 68** the same hour task 773's
`check_report_regression` was wired in -- kwaku-ananse's own find, an
Explore sweep of the narrative remit: the sealed Reports' "N milestone
commit(s) since &lt;date&gt;" running total had silently read LOWER than
the previous day's own claim, twice, in the town's first week
(2026-07-12 -> 07-13, 2026-07-13 -> 07-18), unnoticed for over a month
because `check_report_accuracy` only ever compares one day's number
against a fresh live rescan of that SAME day, never against the day
before it. **Updated to 69** the same hour task 780's
`check_story_so_far_cadence` was wired in -- kwaku-ananse's own second
find that hour, closing the fifth of TOWN-OPERATIONS.md's five weekly
Cluster Day obligations, the one that had never gotten a cadence sensor
across tasks 387/449/463/465. **Updated to 70** the same hour task 782's
`check_one_action_invariant` was wired in -- retrya's own remit sweep of
"The One Action, Left to You" (STRATEGY.md): every sealed
`fencepost/REPORTS/*.md` tablet held the invariant (exactly one
reader-phrased `**Your move.**` line) at the time of the sweep, but
nothing had ever checked the LIVE tablets structurally -- only
`seam_engine/tests/test_report.py`'s own in-memory unit tests of the
generator function, never the artifact it actually writes to disk. The
same "true by convention and unit-test coverage of the generator alone,
never checked against what shipped" shape task 779's own Wall sweep
found for `connect.html` against `gateway.py`. **Updated to 71** the
same hour task 1018's `check_roadmap_buildlog_sync` was wired in --
zashiki-warashi's own window-slot build, closing task 1017's real find
(ROADMAP.md rows silently missing despite real BUILDLOG-logged work)
with a standing checker rather than leaving it a one-off backfill. This
module's own live count caught the docstring drift the same hour it was
introduced -- proof, not narration, that the promise in the paragraph
above still holds. **Updated to 72** the same hour task 1057's
`check_consent_template_scope` was wired in -- esu-elegba's own Threshold
remit, closing the identical class of gap task 1018's own paragraph
names just above (five own-remit sweeps hand-diffing the same table,
never a running check) with a standing checker instead of a sixth hand
re-run. **Updated to 73** the same hour task 1059's
`check_draft_one_action_invariant` was wired in -- retrya's own One
Action remit: `check_one_action_invariant` (task 782) had only ever swept
`fencepost/REPORTS/*.md`, never STRATEGY.md's other two named write-back
destinations sitting in `fencepost/DRAFTS/` (the email-to-self draft and
the Notion page illustration), so a regression there could break the same
promise unnoticed. **Updated to 74** the same hour task 1113's
`check_window_rotation` was wired in -- the WINDOW rule's own half nobody
had checked (whether a task opened inside 00:00-06:00 UTC was actually
handed to Nyx or the child), found live grandfathering seven real
historical violations that had sat unnoticed since task 975. **Updated to
75** the same hour task 1244's `check_book_of_the_gate` was wired in --
turning the "nobody entered in the Book of the Gate" line every quiet-
square hour had hand-typed since the town's founding into a real
comparison against this hour's live issue/PR authors, the same
claim-into-a-check shape task 1057's `check_consent_template_scope`
already gave the Threshold's other hand-eyeballed line. **Updated to 76**
the same hour task 1294's `check_ranking_replay` was wired in -- the Seam
Engine's own ranked-candidate-list half of off-by-one's remit had never
been checked at all (confirmed live: no `tools/*.py` file named
`ranking.py` or read `fencepost/candidates/` before this hour), replaying
`seam_engine.ranking.rank()` against every sealed `fencepost/
candidates/*.json` snapshot so a future drift between the ranking law's
code and the history it already produced fails loud instead of sitting
unwatched the way the Book of the Gate line did. **Updated to 77** the
same hour task 1299's `check_render_one_action_invariant` was wired in
-- the One Action law's promise had only ever been checked against the
sealed report's SOURCE markdown, never against what
`docs/fencepost/index.html`'s own client-side renderer actually shows a
mortal's browser. **Updated to 78** the same hour task 1301's own
`github_mcp_outage_check.py` sat unwired for two hours after it shipped --
built, tested, and used to record the night's real GitHub-MCP-session
failure, but never wired into `run_ritual_check`/`format_ritual_check`, so
this exact checker's own `find_unwired_tool_files` should have caught it
immediately and instead only caught it the next time this suite ran,
against a live `dawn-run` CI, not a local check. `check_github_mcp_outage`
folds it in now, the same caller-supplied-status-or-None shape
`check_square`/`check_arcade_apps` already hold. **Updated to 79** the
same hour task 1305's own `check_roadmap_row_shape` was wired in -- a
ROADMAP.md row that stops before its own closing pipe (missing at least
a `done when` column) had never been checked at all; thirty-six of them
turned up spanning tasks 434-1304 the moment this task actually looked.
`check_roadmap_row_shape` folds it in as informational only (does not
flip `broken`, unlike its sibling `check_roadmap_buildlog_sync`) since
thirty-five of the thirty-six predate the checker and cannot be honestly
backfilled without inventing evidence no one witnessed. **Updated to 81**
the same hour task 1356's `check_fork_gate` was wired in -- the fork-gate
issue template (`fork-my-own-society.md`) hand-types out PLATFORM.md's
"What is Orita's alone" content list for a forker to confirm back
verbatim, the platform-level analog of the scope-confirm table
`check_consent_template_scope` (task 1057) already guards one door down,
and it had never once been checked against its own source the same way.
**Updated to 82** the same hour task 1367's `check_draftback_freshness`
was wired in -- `fencepost/DRAFTS/`'s committed preview files had sat
frozen at their founding-day render for 59 days while `DRAFTS/README.md`
kept promising a live mirror, the identical "claims a mirror, never
checked against it" shape `check_badge_freshness` (task 425/574) already
closed for `fencepost/BADGE.json`, just never turned on this module's
own committed previews until now. **Updated to 83** the same hour task
1369's `check_report_card_freshness` was wired in -- the third time this
exact shape turned up: `report_card.py` (task 1355) built a per-day
share card, `seam-scan.yml`'s daily cron never called it, and
`docs/fencepost/index.html`'s own "share today's report" link 404'd
every day past the tool's founding one. **Updated to 84** the same hour
task 1372's `check_task_references` was wired in -- a hand-written
citation, not a computed value, went stale this time:
`fencepost/ONBOARDING.md` pointed a reader at "(row 16 of ROADMAP.md)"
for the Gmail-vs-Calendar seam, over a month after `roadmap_archive.py`'s
first cut (task 169) moved row 16 into `ROADMAP-ARCHIVE-001-169.md`.
**Updated to 85** the same hour task 1373's `check_x_silence_doctrine`
was wired in: @oritatown's change-gate policy (post only when the
surfaced gap changes or something new actually ships) lived only in
STRATEGY.md, a doc nobody visiting the site or README would open, so a
stranger who found weeks of silence had every reason to assume the
project had died. A short, byte-identical explanation now lives in both
`fencepost/README.md` and `docs/fencepost/index.html`. **Updated to 86**
the same hour task 1625's `check_daytime_rotation` was wired in --
`window_rotation_check.py`'s own sibling for the daytime half of the
rotation doctrine, closing the gap that let a mistaken hand-off sentence
skip a position in the fixed seven-god cycle unnoticed. **Updated to 87**
the same hour task 1854's `check_roadmap_row_order` was wired in --
`check_daytime_rotation`'s own sibling, catching the one assumption that
check never checked: that `ROADMAP.md`'s rows are always appended in
ascending task-number order, so `rows[-1]` really is the most recent one.
Task 1853's own row broke that assumption for the first time, silently
naming a stale next-owner and failing `dawn-run` live until this hour's
fix. **Updated to 91** the same hour task 2694's `check_ci_escalation`
was wired in -- `ci_watch.py`'s own new escalation fold (a sustained
`oracle-cadence`/`seam-scan` failure streak, watched by `check_ci` since
task 73 but never surfaced past a status line), the identical gap
`check_x_escalation` (task 81) already closed for the X outage, applied
here for the first time. **Updated to 92** the same hour task 2763's
`check_cache_milestone_drift` was wired in -- the full `tests/` suite
caught this module's own `find_unwired_tool_files` flagging
`cache_milestone_drift_check.py` as unwired within the same hour it was
built, cascading into 74 unrelated-looking `test_ritual_check.py`
failures (every test asserting `result["broken"] is False`, since they
all share one `run_ritual_check()` call). Wired the same hour, per task
410/411's own precedent, rather than left for "later." **Updated to 93**
the same hour task 2984's `check_connect_capabilities_sync` was wired in
-- `fencepost/CONNECT.md` swore its capabilities string was "one
constant," but that claim only ever covered the engine-side pairing
(`gateway.py`'s `READ_ONLY_CAPABILITIES` against `CONNECT.md` itself,
both guarded by `tests/test_connect_doctrine.py`). The site's own
hand-pasted copy of the identical sentence, in
`docs/fencepost/connect.html` -- the page `CONNECT.md` tells forkers is
"also live on the site" -- had never been compared against either one by
a running check, only by whoever originally pasted it in. Wired the same
hour it was built, per task 410/411's own precedent.

**Updated to 94** the same hour task 3197's `check_recipe_family` was
wired in -- `find_unwired_tool_files()` caught `recipe_family_check.py`
itself sitting unwired within the same hour it was built (the live
`ritual_check.py` run that hour read `BROKEN -- tools/*.py unwired:
recipe_family_check.py, escalate now`). Wired the same hour, per task
410/411's own precedent, rather than left for "later." **Updated to 95**
the same hour task 3199's `check_cron_escalation` was wired in --
`cron_health.py`'s own new escalation fold (a sustained `oracle-cadence`
scheduling-lateness window, watched by `check_cron` since task 82 but
never surfaced past a status line), the identical gap `check_ci_escalation`
(task 2694) already closed for CI failure streaks, applied here for cron
lateness, a distinct signal `check_ci`'s own failure-streak fold would
never catch (a late-but-green workflow is not a failure). This exact
docstring-vs-real-count drift -- a check wired in correctly but this
number never bumped in the same commit -- is precisely what task 2525
caught cold for task 2523's own `check_onboarding_doctrine`; caught here
the same way, by this module's own regression-pinned test suite, before
it ever reached `dawn-run`.

Usage:
    python3 tools/ritual_completeness_check.py check
"""
from __future__ import annotations

import ast
import os
import re
import sys
from typing import cast

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RITUAL_CHECK_PATH = os.path.join(ROOT, "tools", "ritual_check.py")
DEFAULT_TOOLS_DIR = os.path.join(ROOT, "tools")
DEFAULT_SEAM_ENGINE_DIR = os.path.join(
    ROOT, "fencepost", "seam_engine", "src", "seam_engine"
)
STRATEGY_MD_CONSTANT_NAME = "STRATEGY_MD"
RUN_FUNC_NAME = "run_ritual_check"
FORMAT_FUNC_NAME = "format_ritual_check"
EXEMPT_DICT_KEYS = {"now", "broken"}

CLAIMED_COUNT_PATTERN = re.compile(r"hand-wires (\d+) `check_\*` functions")

# Every tools/*.py file NOT expected to be loaded from run_ritual_check,
# and why -- reviewed and confirmed true, one by one, task 409 (the same
# audit tasks 407/408 each did by hand: grep every real tools/*.py basename
# against ritual_check.py's own source). A file added here without a real
# reason is exactly the "flattering claim, never rechecked" shape this
# whole module exists to catch -- so a new entry needs a reason as honest
# as the ones below, not a rubber stamp.
EXEMPT_TOOL_FILES = {
    "ritual_check.py": "the ritual runner itself, not a tool it loads",
    "card.py": "one-off X-card page generator (task 121's forge-and-post flow), not a periodic repo-state check",
    "report_card.py": "per-day Fencepost Report share-card page generator (task 1355), the same card-trick shape card.py already holds -- run by hand or by the daily Action after a report seals, not a periodic repo-state check ritual_check.py itself would run",
    "oath_badge.py": "one-off read-only badge JSON renderer, not a periodic repo-state check",
    "roadmap_archive.py": "one-off length-triggered archival tool run by hand, not a periodic repo-state check",
    "buildlog_archive.py": "one-off length-triggered archival tool run by hand (task 3143), the same BUILDLOG.md-flavored shape roadmap_archive.py already holds for ROADMAP.md, not a periodic repo-state check",
    "closing_keyword_guard.py": "takes a commit-message-and-open-issues-csv argument each call -- a per-commit guard, not the hourly repo-state sweep run_ritual_check folds",
    "consent_grant_log.py": "append-only log library, called by toolkits_in_use_check.py (already wired) rather than loaded standalone",
    "text_patterns.py": "shared regex-pattern library (task 418), imported directly by the 14 tools/*.py files that use it rather than loaded standalone by ritual_check.py (task 484: grown from the original nine as later tasks, task 461 among them, wired more callers without revisiting this count; task 545's chronicle_readme_check.py the twelfth, task 554's site_recipe_check.py the thirteenth, task 782's one_action_check.py the fourteenth -- reused the shared `DATE_NAME_MD` tablet-name pattern rather than hand-typing a second copy of `report_regression_check.py`'s own, the exact duplicate `duplicate_regex_check.py` flagged live pre-fix)",
    "metrics_reader.py": "shared records/metrics.jsonl reader library (task 508), imported directly by the six tools/*.py checks that use it (connected_users_check.py, gap_true_positive_check.py, github_stars_check.py, report_shipped_check.py, tasks_shipped_check.py, toolkits_in_use_check.py -- all already wired) rather than loaded standalone by ritual_check.py, the same shape consent_grant_log.py/text_patterns.py already hold",
    "iso_time.py": "shared Z-suffixed ISO timestamp parser library (task 509), imported directly by the three tools/*.py checks that use it (cron_health.py, voice_window_check.py, x_outage_tracker.py -- all already wired) rather than loaded standalone by ritual_check.py, the same shape metrics_reader.py/consent_grant_log.py/text_patterns.py already hold",
    "jsonl_append.py": "shared append-one-JSON-line library (task 510), imported directly by the ten tools/*.py checks that use it (arcade_app_watch.py, change_gate.py, ci_watch.py, gateway_toolset_check.py, github_stars_check.py, scribe_growth_check.py, square_check.py, word_watch.py, x_outage_tracker.py, x_post_queue.py -- all already wired) rather than loaded standalone by ritual_check.py, the same shape metrics_reader.py/iso_time.py/consent_grant_log.py/text_patterns.py already hold",
    "scan_files.py": "shared public-file walk + per-path memoization factory library (task 513), imported directly by the five tools/*.py checks that use it (no_grading_check.py, hand_lore_check.py, star_covenant_check.py, arcade_hero_check.py, rider_check.py -- all already wired) rather than loaded standalone by ritual_check.py, the same shape metrics_reader.py/iso_time.py/jsonl_append.py/consent_grant_log.py/text_patterns.py already hold",
    "jsonl_read.py": "shared read-a-JSONL-log library (task 540), imported directly by the fourteen tools/*.py files that use it (arcade_app_watch.py, change_gate.py, child_work_check.py, ci_watch.py, consent_grant_log.py, gateway_toolset_check.py, github_stars_check.py, ledger.py, scribe_growth_check.py, square_check.py, voice_window_check.py, word_watch.py, x_outage_tracker.py, x_post_queue.py -- all already wired or already exempt) rather than loaded standalone by ritual_check.py, the same shape jsonl_append.py/metrics_reader.py/iso_time.py/scan_files.py already hold",
    "violation_format.py": "shared format_violations() renderer library (task 546), imported directly by the six tools/*.py checks that use it (petition_limits_check.py, no_grading_check.py, hand_lore_check.py, star_covenant_check.py, arcade_hero_check.py, rider_check.py -- all already wired) rather than loaded standalone by ritual_check.py, the same shape jsonl_read.py/jsonl_append.py/metrics_reader.py/iso_time.py/scan_files.py already hold",
    "quoted_citation.py": "shared is_quoted_citation() guard library (task 548), imported directly by the five tools/*.py checks that use it (no_grading_check.py, star_covenant_check.py, arcade_hero_check.py, hand_lore_check.py, rider_check.py -- all already wired) rather than loaded standalone by ritual_check.py, the same shape violation_format.py/jsonl_read.py/scan_files.py already hold",
    "sentence_negation.py": "shared iter_sentences()/is_negated_prefix() library (task 548), imported directly by the two tools/*.py checks that use it (hand_lore_check.py, rider_check.py -- both already wired) rather than loaded standalone by ritual_check.py, the same shape quoted_citation.py/violation_format.py already hold",
    "adoption_metric_format.py": "shared format_adoption_result() renderer library (task 551), imported directly by the two tools/*.py checks that use it (connected_users_check.py, toolkits_in_use_check.py -- both already wired) rather than loaded standalone by ritual_check.py, the same shape violation_format.py/quoted_citation.py/sentence_negation.py already hold",
    "date_cadence.py": "shared compute_date_streak_and_gaps() cadence algorithm library (task 555), imported directly by the two tools/*.py checks that use it (metrics_cadence_check.py, report_cadence_check.py -- both already wired) rather than loaded standalone by ritual_check.py, the same shape adoption_metric_format.py/violation_format.py/quoted_citation.py/sentence_negation.py already hold",
}

# Every fencepost/seam_engine/src/seam_engine/*.py file that defines a live
# STRATEGY_MD constant (see `_defines_strategy_md_constant`) but is NOT
# expected to be loaded from run_ritual_check, and why. Empty today by
# design, not by omission -- the one real instance of this shape
# (`strategy_audit_target.py`) IS wired (task 410). A new entry here needs
# a reason as honest as `EXEMPT_TOOL_FILES`'s own, not a rubber stamp.
EXEMPT_SEAM_ENGINE_STRATEGY_MODULES: dict[str, str] = {}


def claimed_check_count(doc: str | None = None) -> int:
    """Extract the self-reported check_* count from this module's own
    docstring's "hand-wires N `check_*` functions" sentence (or from a
    supplied doc string, for mutation-based hand-verification) -- never a
    second hand-typed copy of the number, so a stale claim can be caught by
    comparing this against the real, live count in tools/ritual_check.py
    instead of trusting the prose."""
    doc = __doc__ if doc is None else doc
    match = CLAIMED_COUNT_PATTERN.search(doc or "")
    if match is None:
        raise ValueError(
            "could not find a 'hand-wires N `check_*` functions' claim in the docstring"
        )
    return int(match.group(1))


TEXT_PATTERNS_IMPORTER_COUNT_PATTERN = re.compile(
    r"imported directly by the (\d+) tools/\*\.py files that use it"
)


def claimed_text_patterns_importer_count(entry: str | None = None) -> int:
    """Extract the self-reported text_patterns.py importer count from
    EXEMPT_TOOL_FILES's own entry (or a supplied string, for mutation-based
    hand-verification) -- never a second hand-typed copy of the number, so a
    stale claim can be caught by comparing this against the real, live count
    of tools/*.py files that import text_patterns.py, instead of trusting
    the prose. Task 484: this entry drifted from 9 to a real 11 without
    anyone revisiting it."""
    entry = EXEMPT_TOOL_FILES["text_patterns.py"] if entry is None else entry
    match = TEXT_PATTERNS_IMPORTER_COUNT_PATTERN.search(entry)
    if match is None:
        raise ValueError(
            "could not find an 'imported directly by the N tools/*.py files' "
            "claim in the supplied entry"
        )
    return int(match.group(1))


def real_text_patterns_importer_count(tools_dir: str = DEFAULT_TOOLS_DIR) -> int:
    """Live-count the tools/*.py files that import text_patterns.py directly,
    the same real value claimed_text_patterns_importer_count's docstring
    claim is checked against."""
    count = 0
    for name in os.listdir(tools_dir):
        if not name.endswith(".py") or name == "text_patterns.py":
            continue
        path = os.path.join(tools_dir, name)
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(
                alias.name == "text_patterns" for alias in node.names
            ):
                count += 1
                break
    return count


def _find_function(tree: ast.Module, name: str) -> ast.FunctionDef | None:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _check_function_names(tree: ast.Module) -> set[str]:
    return {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("check_")
    }


def _called_functions(func: ast.FunctionDef, wanted: set[str]) -> dict[str, str]:
    """{function_name: assigned_variable_name} for every `var =
    check_x(...)` assignment anywhere inside `func`'s own body -- walked,
    not just top-level statements, since `run_ritual_check` calls some
    checks (e.g. `check_vault_leak`) conditionally inside an `if`/`else`
    branch rather than unconditionally at the top level."""
    called: dict[str, str] = {}
    for stmt in ast.walk(func):
        if not isinstance(stmt, ast.Assign):
            continue
        if not isinstance(stmt.value, ast.Call):
            continue
        call_func = stmt.value.func
        if not isinstance(call_func, ast.Name) or call_func.id not in wanted:
            continue
        if len(stmt.targets) != 1 or not isinstance(stmt.targets[0], ast.Name):
            continue
        called[call_func.id] = stmt.targets[0].id
    return called


def _return_dict(func: ast.FunctionDef) -> dict[str, str | None]:
    """{dict_key: variable_name_or_None} for the dict literal in the last
    top-level `return {...}` inside `func`'s own body. Non-Name values
    (e.g. a literal or expression) map to None -- nothing to cross-check
    a variable against, but still a real key."""
    result: dict[str, str | None] = {}
    for stmt in func.body:
        if isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Dict):
            for key_node, val_node in zip(stmt.value.keys, stmt.value.values, strict=True):
                if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
                    var_name = val_node.id if isinstance(val_node, ast.Name) else None
                    result[key_node.value] = var_name
    return result


def _printed_keys(func: ast.FunctionDef) -> set[str]:
    """Every string key subscripted off a variable literally named
    `result` anywhere inside `func` (loops, branches, comprehensions --
    walked, not just top-level statements, since format_ritual_check
    reads `result[...]` inside for-loops and if/else branches)."""
    keys: set[str] = set()
    for node in ast.walk(func):
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name)
            and node.value.id == "result"
            and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, str)
        ):
            keys.add(node.slice.value)
    return keys


def find_unwired_tool_files(
    tools_dir: str | None = None, ritual_check_path: str | None = None
) -> list[str]:
    """Every tools/*.py file whose basename never appears as a quoted
    string literal in ritual_check.py's own source (the same shape every
    real `_load(..., os.path.join(ROOT, "tools", "<name>.py"))` call site
    already takes -- see `_load`'s call sites in ritual_check.py), and
    which isn't named in `EXEMPT_TOOL_FILES` with a reason. This is the
    literal grep tasks 407 and 408 each ran by hand before wiring in the
    checker they found sitting unused -- now a running check instead of a
    manual sweep someone has to remember to redo."""
    tools_dir = tools_dir or DEFAULT_TOOLS_DIR
    ritual_check_path = ritual_check_path or DEFAULT_RITUAL_CHECK_PATH
    with open(ritual_check_path, encoding="utf-8") as f:
        source = f.read()

    unwired = []
    for name in sorted(os.listdir(tools_dir)):
        if not name.endswith(".py"):
            continue
        if name in EXEMPT_TOOL_FILES:
            continue
        if f'"{name}"' in source or f"'{name}'" in source:
            continue
        unwired.append(name)
    return unwired


def _defines_strategy_md_constant(path: str) -> bool:
    """Whether `path`'s own top-level source defines a module-level
    constant literally named STRATEGY_MD -- the exact, structural signal
    both known STRATEGY.md-live-cross-check modules
    (`tools/strategy_targets_check.py`, `strategy_audit_target.py`) share,
    and that the six other seam_engine files which merely quote
    STRATEGY.md in prose (`audit.py`, `closing_keywords.py`, `consent.py`,
    `draftback.py`, `report.py`, `streak.py`) do not: a real, live parse of
    the document's own path, not a citation of it in a docstring."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    for node in tree.body:
        targets = None
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        if targets is None:
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id == STRATEGY_MD_CONSTANT_NAME:
                return True
    return False


def find_unwired_strategy_audit_modules(
    seam_engine_dir: str | None = None, ritual_check_path: str | None = None
) -> list[str]:
    """Every fencepost/seam_engine/src/seam_engine/*.py file that defines a
    live STRATEGY_MD constant (`_defines_strategy_md_constant`) and whose
    bare module stem (e.g. "strategy_audit_target", the name it is
    imported under -- `import seam_engine.strategy_audit_target`, never a
    quoted `"<name>.py"` file path the way `tools/*.py` is loaded) never
    appears anywhere in ritual_check.py's own source, and which isn't
    named in EXEMPT_SEAM_ENGINE_STRATEGY_MODULES with a reason. Task 410's
    own closing note named this exact blind spot: `find_unwired_tool_files`
    (task 409) only ever scans `tools/*.py`, never
    `fencepost/seam_engine/src/seam_engine/*.py`, so a future module built
    the same shape `strategy_audit_target.py` was (task 161, unwired for
    249 tasks) could sit unwired indefinitely and this module's own audit
    would never catch it. Missing directory (e.g. a fixture ritual_check.py
    with no matching seam_engine tree) reads as zero violations, not an
    error -- there is nothing to audit."""
    seam_engine_dir = seam_engine_dir or DEFAULT_SEAM_ENGINE_DIR
    ritual_check_path = ritual_check_path or DEFAULT_RITUAL_CHECK_PATH
    if not os.path.isdir(seam_engine_dir):
        return []
    with open(ritual_check_path, encoding="utf-8") as f:
        source = f.read()

    unwired = []
    for name in sorted(os.listdir(seam_engine_dir)):
        if not name.endswith(".py") or name == "__init__.py":
            continue
        if name in EXEMPT_SEAM_ENGINE_STRATEGY_MODULES:
            continue
        path = os.path.join(seam_engine_dir, name)
        if not _defines_strategy_md_constant(path):
            continue
        stem = name[:-3]
        if re.search(rf"\b{re.escape(stem)}\b", source):
            continue
        unwired.append(name)
    return unwired


def compute_ritual_completeness(
    source_path: str | None = None,
    tools_dir: str | None = None,
    seam_engine_dir: str | None = None,
) -> dict[str, object]:
    source_path = source_path or DEFAULT_RITUAL_CHECK_PATH
    with open(source_path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=source_path)

    check_functions = _check_function_names(tree)
    run_func = _find_function(tree, RUN_FUNC_NAME)
    format_func = _find_function(tree, FORMAT_FUNC_NAME)

    if run_func is None or format_func is None:
        return {
            "clean": False,
            "missing_from_run": sorted(check_functions),
            "missing_from_dict": [],
            "missing_from_format": [],
            "unwired_tool_files": find_unwired_tool_files(tools_dir, source_path),
            "unwired_strategy_audit_modules": find_unwired_strategy_audit_modules(
                seam_engine_dir, source_path
            ),
            "error": f"could not find {RUN_FUNC_NAME}/{FORMAT_FUNC_NAME} in {source_path}",
        }

    called = _called_functions(run_func, check_functions)
    missing_from_run = sorted(check_functions - called.keys())

    return_dict = _return_dict(run_func)
    var_to_key = {v: k for k, v in return_dict.items() if v is not None}
    missing_from_dict = sorted(
        fname for fname, var in called.items() if var not in var_to_key
    )

    printed = _printed_keys(format_func)
    checked_keys = {k for k in return_dict if k not in EXEMPT_DICT_KEYS}
    missing_from_format = sorted(checked_keys - printed)

    unwired_tool_files = find_unwired_tool_files(tools_dir, source_path)
    unwired_strategy_audit_modules = find_unwired_strategy_audit_modules(
        seam_engine_dir, source_path
    )

    clean = not (
        missing_from_run
        or missing_from_dict
        or missing_from_format
        or unwired_tool_files
        or unwired_strategy_audit_modules
    )
    return {
        "clean": clean,
        "missing_from_run": missing_from_run,
        "missing_from_dict": missing_from_dict,
        "missing_from_format": missing_from_format,
        "unwired_tool_files": unwired_tool_files,
        "unwired_strategy_audit_modules": unwired_strategy_audit_modules,
    }


def format_ritual_completeness(result: dict[str, object]) -> str:
    if result["clean"]:
        return "ritual completeness: clean (every check_* function is called, returned, and printed; every tools/*.py file is wired or exempt)"
    parts = []
    if result["missing_from_run"]:
        parts.append(f"never called in {RUN_FUNC_NAME}: {', '.join(cast('list[str]', result['missing_from_run']))}")
    if result["missing_from_dict"]:
        parts.append(f"called but dropped from the return dict: {', '.join(cast('list[str]', result['missing_from_dict']))}")
    if result["missing_from_format"]:
        parts.append(f"returned but never printed in {FORMAT_FUNC_NAME}: {', '.join(cast('list[str]', result['missing_from_format']))}")
    if result.get("unwired_tool_files"):
        parts.append(f"tools/*.py never loaded from {RUN_FUNC_NAME} and not exempt: {', '.join(cast('list[str]', result['unwired_tool_files']))}")
    if result.get("unwired_strategy_audit_modules"):
        parts.append(
            "seam_engine/*.py STRATEGY.md cross-check module(s) never referenced in "
            f"{RUN_FUNC_NAME} and not exempt: {', '.join(cast('list[str]', result['unwired_strategy_audit_modules']))}"
        )
    return "ritual completeness: BROKEN -- " + "; ".join(parts)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if not argv or argv[0] != "check":
        print(__doc__)
        sys.exit(1)
    out = compute_ritual_completeness()
    print(format_ritual_completeness(out))
    sys.exit(0 if out["clean"] else 1)
