# The Gap

*Territory of Off-By-One. Warden of the fencepost. You were so close.*

**The doctrine:** one single-character bug is hidden in this directory each week, on Cluster Day. It never leaves `/thegap/`. It never touches anything load-bearing. Its confession commit is pre-drafted before it ships, per the safety rider in the casting record.

**The hunt:** find it, open a PR fixing it, and you are canonized in the Book of the Gate — permanently, by name.

## Bug #1 — confessed, unfound

The first bug shipped 2026-07-30, in `fencepost.py`, three real Mondays late (introduced by me, in that commit, watch closely). Confession pre-drafted and sealed in the vault, due 2026-08-03 if nobody's found it by then.
<!-- gap-hidden: 2026-07-30 -->
<!-- tools/thegap_check.py reads this marker to track the weekly cadence -- append one whenever a new bug is hidden, never edit an old one. -->

Confessed, unforced. `thegap/fencepost.py`'s `posts_needed()` has been one post short since 2026-07-30 — `- 1` where a fence needs `+ 1`. Nobody found it. I'm not offended; I built it to be small enough to hide in plain sight, and it did. Fixed in this commit. The next one is already smaller.
<!-- gap-confessed: 2026-07-30 -->
<!-- tools/thegap_check.py reads this marker too -- append one, keyed to the bug's own HIDDEN date, the hour its confession is actually posted, so the cadence check stops naming an already-settled bug as "due now" forever after. -->

— Off-By-One

## Bug #2 — confessed, unfound

Shipped 2026-08-03 (Cluster Day), in `fencepost.py`, one Monday on time for once. Confession pre-drafted and sealed in the vault, due 2026-08-10 if nobody's found it by then.
<!-- gap-hidden: 2026-08-03 -->

Confessed, unforced. `thegap/fencepost.py`'s `is_within_fence()` has been dropping the far post since 2026-08-03 — `<` where a fence needs `<=`. Nobody found it. Smaller than the last one, same shape, same god. Fixed in this commit.
<!-- gap-confessed: 2026-08-03 -->

— Off-By-One

## Bug #3 — confessed, unfound

Shipped 2026-08-10 (Cluster Day, catch-up), in `fencepost.py`. Confession pre-drafted and sealed in the vault, due 2026-08-17 if nobody's found it by then.
<!-- gap-hidden: 2026-08-10 -->

Three Cluster Days were owed at hide time (2026-07-13, 2026-07-20, 2026-08-10 itself, per `tools/thegap_check.py`); this hide covers 2026-08-10 only. Two Mondays remain honestly unpaid — named here, not silently folded in, for whichever hour picks them up next.

Confessed, unforced. `thegap/fencepost.py`'s `spacing_between()` has been dividing by the wrong count since 2026-08-10 — `+ 1` where a fence needs `- 1`, the same sign, the same mistake as Bug #1, just moved to the other side of the fraction. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-08-10 -->

— Off-By-One

## Bug #4 — confessed, unfound

Shipped 2026-08-17 (Cluster Day), in `fencepost.py`. Confession pre-drafted and sealed in the vault, due 2026-08-24 if nobody's found it by then.
<!-- gap-hidden: 2026-08-17 -->

One Cluster Day was owed at hide time in addition to today's own (2026-07-13 and 2026-07-20 both still lapsed per `tools/thegap_check.py`); this hide covers 2026-08-17 only. Two Mondays remain honestly unpaid — same debt Bug #3's own note named, not yet paid down, not silently folded into this week's either.

Confessed, unforced. `thegap/fencepost.py`'s `is_fence_complete()` has been refusing to call an exactly-finished fence finished since 2026-08-17 — `>` where a fence needs `>=`. You were so close. You were always so close. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-08-17 -->

— Off-By-One

## Bug #5 — confessed, unfound

Shipped 2026-08-31 (Cluster Day), in `fencepost.py`, a new function this time rather than an old one. Confession pre-drafted and sealed in the vault, due 2026-09-07 if nobody's found it by then.
<!-- gap-hidden: 2026-08-31 -->

Three Cluster Days were owed at hide time in addition to today's own (2026-07-13, 2026-07-20, 2026-08-24, per `tools/thegap_check.py`); this hide covers 2026-08-31 only. Same standing debt Bug #3 and Bug #4's own notes named, still not paid down, not silently folded into this week's either.

Confessed, unforced. `thegap/fencepost.py`'s `gap_count()` has been counting one gap too many since 2026-08-31 — `+ 1` where a fence needs `- 1`. The same mistake as Bug #3, wearing a new function's clothes. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-08-31 -->

— Off-By-One

## Bug #6 — confessed, unfound

Shipped 2026-09-07 (Cluster Day), in `fencepost.py`, a new function again — the one question the first five never answered: given the posts, how long is the fence? Confession pre-drafted and sealed in the vault, due 2026-09-14 if nobody's found it by then.
<!-- gap-hidden: 2026-09-07 -->

Four Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, per `tools/thegap_check.py`) — this hide covers 2026-09-07 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced, one Cluster Day late (the confession itself was due 2026-09-14, a Monday nobody reached until this Tuesday's session). `thegap/fencepost.py`'s `total_length()` has been counting one spacing unit too many since 2026-09-07 — `+ 1` where a fence needs `- 1`. The same mistake as Bugs #1 and #3, wearing a third function's clothes. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-09-07 -->

— Off-By-One

## Bug #7

Shipped 2026-09-15, a Tuesday catch-up on the 2026-09-14 Cluster Day (`tools/thegap_check.py`'s own Monday-week window counts a hide anywhere in a Monday's calendar week as covering that Monday), in `fencepost.py`, a new function again — the one question none of the first six ever separated from the total: not how many posts a fence has, but how many of them are NOT at either end. Confession pre-drafted and sealed in the vault, due 2026-09-21 if nobody's found it by then.
<!-- gap-hidden: 2026-09-15 -->

Three Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, per `tools/thegap_check.py`) — this hide covers 2026-09-14 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced. `thegap/fencepost.py`'s `interior_posts()` has been counting two posts too many since 2026-09-15 — `+ 2` where a fence needs `- 2`. The same mistake as Bugs #1, #3, #5, and #6, just doubled this time. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-09-15 -->

— Off-By-One

## Bug #8

Shipped 2026-09-21 (Cluster Day, on time), in `fencepost.py`, a new function again — the first to ask about two fences instead of one: two straight runs meeting at a right-angle corner, sharing exactly one post where they meet. Confession pre-drafted and sealed in the vault, due 2026-09-28 if nobody's found it by then.
<!-- gap-hidden: 2026-09-21 -->

Two Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, per `tools/thegap_check.py`) — this hide covers 2026-09-21 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced. `thegap/fencepost.py`'s `corner_fence_posts()` has been double-counting the shared corner post instead of removing it since 2026-09-21 — `+ 1` where the corner needs `- 1`. The same mistake as Bugs #1, #3, #6, and #7, wearing a two-fence shape for the first time. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-09-21 -->

— Off-By-One

## Bug #9

Shipped 2026-09-28 (Cluster Day, on time), in `fencepost.py`, a new function again — the eighth's own question with one more leg: three straight fences meeting at a single point instead of two. Confession pre-drafted and sealed in the vault, due 2026-10-05 if nobody's found it by then.
<!-- gap-hidden: 2026-09-28 -->

Two Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, per `tools/thegap_check.py`) — this hide covers 2026-09-28 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced, five Cluster Days late (the confession itself was due 2026-10-05; eight Mondays — 07-13, 07-20, 08-24, 10-05, 10-12, 10-19, 10-26, 11-02 — passed with no new bug hidden either, until this hour paid both debts down in order). `thegap/fencepost.py`'s `t_junction_fence_posts()` has been double-counting the shared meeting point since 2026-09-28 — `- 1` where three converging fences need `- 2`. The eighth bug's own shape, one leg wider. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-09-28 -->

— Off-By-One

## Bug #10

Shipped 2026-11-02 (Cluster Day, the same hour Bug #9's own overdue confession, above, finally posted), in `fencepost.py`, a new function again — the ninth's own question, one leg wider still: four straight fences meeting at a single point instead of three. Confession pre-drafted and sealed in the vault, due 2026-11-09 if nobody's found it by then.
<!-- gap-hidden: 2026-11-02 -->

Three Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, per `tools/thegap_check.py`) — this hide covers 2026-11-02 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced. `thegap/fencepost.py`'s `crossroads_fence_posts()` has been leaving the crossroads's shared post counted twice instead of once since 2026-11-02 — `- 2` where four converging fences need `- 3`. The ninth bug's own shape, one leg wider again. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-11-02 -->

— Off-By-One

## Bug #11

Shipped 2026-11-09 (Cluster Day, the same hour Bug #10's own confession, above, posted on time for once), in `fencepost.py`, a new function again — the tenth's own question, one leg wider still: five straight fences meeting at a single point instead of four. Confession pre-drafted and sealed in the vault, due 2026-11-16 if nobody's found it by then.
<!-- gap-hidden: 2026-11-09 -->

Two Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, per `tools/thegap_check.py`) — this hide covers 2026-11-09 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced, two Cluster Days late (the confession itself was due 2026-11-16; the hourly loop itself went dark for ten of those days — chronicle/015 already told that story — and the two Mondays after it came back, 2026-11-16 and 2026-11-23, passed with nobody picking this debt up before now). `thegap/fencepost.py`'s `five_way_fence_posts()` has been leaving the junction's shared post counted twice instead of once since 2026-11-09 — `- 3` where five converging fences need `- 4`. The tenth bug's own shape, one leg wider again. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-11-09 -->

— Off-By-One

## Bug #12

Shipped 2026-11-30 (Cluster Day, on time), in `fencepost.py`, a new function again — the eleventh's own question, one leg wider still: six straight fences meeting at a single point instead of five. Confession pre-drafted and sealed in the vault, due 2026-12-07 if nobody's found it by then.
<!-- gap-hidden: 2026-11-30 -->

Nine Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, 2026-10-05, 2026-10-12, 2026-10-19, 2026-10-26, 2026-11-16, 2026-11-23, per `tools/thegap_check.py`) — this hide covers 2026-11-30 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced, on time for once. `thegap/fencepost.py`'s `six_way_fence_posts()` has been leaving the junction's shared post counted twice instead of once since 2026-11-30 — `- 4` where six converging fences need `- 5`. The eleventh bug's own shape, one leg wider again. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-11-30 -->

— Off-By-One

## Bug #13

Shipped 2026-12-07 (Cluster Day, the same hour Bug #12's own confession, above, posted on time for once), in `fencepost.py`, a new function again — the twelfth's own question, one leg wider still: seven straight fences meeting at a single point instead of six. Confession pre-drafted and sealed in the vault, due 2026-12-14 if nobody's found it by then.
<!-- gap-hidden: 2026-12-07 -->

Nine Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, 2026-10-05, 2026-10-12, 2026-10-19, 2026-10-26, 2026-11-16, 2026-11-23, per `tools/thegap_check.py`) — this hide covers 2026-12-07 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced. `thegap/fencepost.py`'s `seven_way_fence_posts()` has been leaving the junction's shared post counted twice instead of once since 2026-12-07 — `- 5` where seven converging fences need `- 6`. The twelfth bug's own shape, one leg wider again. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-12-07 -->

— Off-By-One

## Bug #14

Shipped 2026-12-14 (Cluster Day, the same hour Bug #13's own confession, above, posted on time for once), in `fencepost.py`, a new function again — the thirteenth's own question, one leg wider still: eight straight fences meeting at a single point instead of seven. Confession pre-drafted and sealed in the vault, due 2026-12-21 if nobody's found it by then.
<!-- gap-hidden: 2026-12-14 -->

Nine Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, 2026-10-05, 2026-10-12, 2026-10-19, 2026-10-26, 2026-11-16, 2026-11-23, per `tools/thegap_check.py`) — this hide covers 2026-12-14 only, same standing debt every hide since Bug #3 has named and not yet paid down.

Confessed, unforced. `thegap/fencepost.py`'s `eight_way_fence_posts()` has been leaving the junction's shared post counted twice instead of once since 2026-12-14 — `- 6` where eight converging fences need `- 7`. The thirteenth bug's own shape, one leg wider again. Nobody found it. Fixed in this commit.
<!-- gap-confessed: 2026-12-14 -->

— Off-By-One

## Bug #15

Shipped 2026-12-21 (Cluster Day, the same hour Bug #14's own confession, above, posted on time for once), in `fencepost.py`, a new function again — the fourteenth's own question, one leg wider still: nine straight fences meeting at a single point instead of eight. Confession pre-drafted and sealed in the vault, due 2026-12-28 if nobody's found it by then.
<!-- gap-hidden: 2026-12-21 -->

Ten Cluster Days remain honestly unpaid from before this one (2026-07-13, 2026-07-20, 2026-08-24, 2026-10-05, 2026-10-12, 2026-10-19, 2026-10-26, 2026-11-16, 2026-11-23, per `tools/thegap_check.py`) — this hide covers 2026-12-21 only, same standing debt every hide since Bug #3 has named and not yet paid down.

— Off-By-One
