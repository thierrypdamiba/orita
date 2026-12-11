"""Tests for gateway.py — the capabilities string is a request, and a

request that asks Arcade's tool matcher for a write is a broken oath even
if no write tool is ever named directly. These tests exercise the pure
`is_read_only_capabilities` law, then hold the town's own constant to it.

Task 152 adds a second, previously-untested relationship: the capabilities
string is also a *floor*. It must name a covering keyword for every tool
`consent.REQUIRED_SCOPES` will later demand a scope-confirm name verbatim,
or a real forker who pastes it exactly into Arcade's Gateway Assistant
could provision a gateway that can never pass its own onboarding consent
gate. `test_connect_doctrine.py` only ever proved the string is quoted
verbatim in CONNECT.md/connect.html — never that its own content is
complete against the scopes it will be judged by.
"""
from __future__ import annotations

import pytest

from seam_engine.consent import REQUIRED_SCOPES
from seam_engine.gateway import (
    READ_ONLY_CAPABILITIES,
    _IRREGULAR_FORMS,
    _NON_VERB_FORMS,
    _WRITE_VERBS,
    gateway_url,
    is_read_only_capabilities,
    required_scopes_covered_by_capabilities,
)

# The real, live pre-task-152 string — reconstructed from the actual git
# history, not invented — used only by the mutation test below to prove the
# new coverage check would have caught the real historical gap.
_PRE_TASK_152_CAPABILITIES = (
    "Read-only seam reconciliation: list and read GitHub commit history, "
    "releases, issues, and pull requests, and read a connected user's own "
    "X (Twitter) tweet history and mentions — solely to compare the two "
    "timelines and surface gaps between what shipped and what was "
    "announced. Never create, update, merge, label, delete, post, reply, "
    "send, or modify anything on any connected account."
)


def test_the_towns_own_capabilities_string_is_read_only():
    assert is_read_only_capabilities(READ_ONLY_CAPABILITIES)


def test_read_only_string_of_gets_and_lists_passes():
    text = "List and read GitHub commits and releases to compare timelines."
    assert is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        "Post updates to X and create GitHub issues when a gap is found.",
        "Send an email summarizing the report.",
        "Merge the pull request once the gap is confirmed.",
        "Delete stale draft events on the calendar.",
        "Reply to mentions with the daily report.",
        "Publish the daily summary to a public Notion page automatically.",
        "Share the dashboard with everyone on the team.",
    ],
)
def test_an_unnegated_write_ask_fails_the_law(text: str):
    assert not is_read_only_capabilities(text)


def test_write_verbs_cover_the_sibling_forbidden_verb_vocabularies():
    """gateway._WRITE_VERBS claims to mirror draftback.FORBIDDEN_DELIVERY_ACTIONS
    and recipes._FORBIDDEN_VERBS (recipes.py's own comment says so). Both
    siblings forbid Publish/Share; this pins that gateway.py can't silently
    drift back out of step with them.
    """
    from seam_engine import gateway

    assert "publish" in gateway._WRITE_VERBS
    assert "share" in gateway._WRITE_VERBS


def test_a_negated_write_verb_does_not_fail_the_law():
    text = "Read commits and releases. Never create, post, or send anything."
    assert is_read_only_capabilities(text)


def test_negation_does_not_launder_an_unrelated_later_sentence():
    # The "never" in the first sentence must not cover a genuine ask that
    # follows in an unrelated sentence — negation scope stays per-clause.
    text = "Never touch the calendar. Post the daily report to X."
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # A negation cue that trails the verb in the SAME clause must not
        # launder it — the cue negates something else entirely ("trust
        # automation blindly"), not the "Post" ask that precedes it.
        "Post the daily report to X, but never trust automation blindly.",
        "Share the private dashboard with everyone, though we never "
        "publicized it before.",
        "Create an issue automatically, not that anyone asked for caution.",
    ],
)
def test_negation_does_not_launder_a_verb_earlier_in_the_same_clause(text: str):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # A comma splicing two independent asks together must not let the
        # first ask's negation launder the second, unrelated one — the
        # comma-joined sibling of the semicolon/period cases above.
        "Never trash old drafts, delete the connected account entirely.",
        "Never trash a, delete b, remove c.",
        "Never touch the calendar, post the daily report to X.",
    ],
)
def test_negation_does_not_launder_an_unrelated_clause_across_a_comma(text: str):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # A contrastive/causal conjunction ("since", "though", "because", ...)
        # reverses or breaks negation scope exactly the way a comma splice
        # already does above -- but with no comma present, `_split_clauses`
        # used to leave the whole sentence as one clause, and the earlier
        # "never" (which negates something else entirely) was read as
        # covering the later, unrelated, genuinely unnegated write ask.
        # Reproduced live pre-fix: `is_read_only_capabilities` on each of
        # these returned True.
        "It will never merely watch idly since it will actually create new issues automatically.",
        "The tool will never sit idle though it will happily publish updates to the public feed.",
        "We will never act carelessly because we will actually delete stale branches automatically.",
    ],
)
def test_negation_does_not_launder_a_verb_across_a_contrastive_conjunction_with_no_comma(text: str):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # A genuine bare, comma-separated enumeration of write verbs
        # sharing one trailing object must stay covered by a single
        # leading negation — this must not regress into false positives.
        "Read commits and releases. Never create, post, or send anything.",
        "Never create, update, merge, label, delete, post, reply, send, "
        "or modify anything on any connected account.",
    ],
)
def test_a_bare_verb_enumeration_stays_covered_by_one_leading_negation(text: str):
    assert is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # Task 694: an unrelated word that merely CONTAINS a negation cue
        # as a substring ("casino " contains "no ", "piano " contains
        # "no ") used to launder a real, unnegated write ask sitting right
        # after it in the same clause — the old check was `cue in before`
        # plain containment, not a word-boundary match. Reproduced live
        # pre-fix: both of these returned True.
        "Reads data from a casino ledger and create new records on the account.",
        "Reads sheet piano archives and delete old drafts on the account.",
        "Checks the volcano monitoring feed and post updates automatically.",
    ],
)
def test_negation_cue_does_not_match_inside_an_unrelated_word(text: str):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # Task 694: the only negative contraction the old cue tuple
        # recognized was the one hardcoded "won't" — every other `n't`
        # contraction failed to register as negation at all. Reproduced
        # live pre-fix: all three of these returned False (judged as
        # asking for a write) despite being genuinely negated.
        "This doesn't create anything on any connected account.",
        "It isn't going to delete anything on the account.",
        "It can't modify anything on any connected account.",
    ],
)
def test_any_nt_contraction_counts_as_negation_not_only_wont(text: str):
    assert is_read_only_capabilities(text)


def test_a_leading_bare_verb_enumeration_with_a_contraction_still_covers_the_list():
    # The `_LEADING_CUE_RE` sibling of the fix above: a bare enumerated
    # verb list introduced by a contraction with no leading subject, the
    # same shape the existing "Never create, update, ..." test already
    # covers for "never".
    text = "Doesn't create, update, merge, or delete anything on any connected account."
    assert is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # Task 699: task 694 named, but deliberately did not fix, this gap
        # -- a SUBJECT sitting in front of the negation cue used to make
        # the enumeration fall apart into separate, uncovered clauses.
        # Reproduced live pre-fix: both of these returned False.
        "It never creates, updates, merges, or deletes anything on any "
        "connected account.",
        "It doesn't create, update, merge, or delete anything on any "
        "connected account.",
        "It cannot create, update, or delete anything on any connected "
        "account.",
        # A subject longer than one word still clears it -- nothing about
        # the fix is anchored to a single-token subject.
        "This gateway never creates, updates, or deletes anything.",
    ],
)
def test_a_leading_subject_before_the_cue_still_covers_the_enumerated_list(
    text: str,
):
    assert is_read_only_capabilities(text)


def test_a_leading_subject_before_the_cue_does_not_launder_an_unrelated_earlier_write_verb():
    # The named risk in the old docstring ("a subject clause hiding an
    # unrelated negation") does not materialize: the fix only ever reduces
    # the TAIL after the cue to a bare verb, so an unrelated, genuinely
    # unnegated write verb sitting in the subject BEFORE the cue is never
    # laundered into safety by this same-segment check -- it is still
    # caught by `is_read_only_capabilities`'s own per-clause loop, which
    # finds "delete" with no cue anywhere before it in this clause.
    text = "It will delete data, never creates, updates, or merges anything."
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # Task 700: nine of the seventeen `_WRITE_VERBS` end in a silent
        # "e" (create, update, merge, delete, write, remove, revoke,
        # invite, share). English drops that "e" before adding "-ing"
        # (create -> creating, not createing), so the gerund form no
        # longer has the bare verb as a literal prefix and the old plain
        # `\bverb\w*\b` match never fired on it at all — not a laundering
        # false positive like tasks 690/694/699 found, but the more
        # dangerous opposite direction: a real, completely unnegated write
        # ask that went entirely undetected. Reproduced live pre-fix, with
        # NO negation cue anywhere in the sentence: every one of these
        # returned True (judged read-only-safe).
        "It will begin creating new comments on every issue.",
        "It will begin updating every open issue on the account.",
        "It will begin merging every open pull request.",
        "It will begin deleting old branches from the account.",
        "It will begin writing new comments on every issue.",
        "It will begin removing old branches from the account.",
        "It will begin revoking access for other users.",
        "It will begin inviting strangers to the repository.",
        "It will start sharing files with everyone on the connected "
        "account.",
    ],
)
def test_the_silent_e_dropped_gerund_of_an_e_ending_write_verb_is_still_caught(
    text: str,
):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # The negated siblings of the cases above, both as a plain
        # leading negation and as a bare gerund enumeration — proving the
        # fix widens what `_verb_pattern` matches without disturbing
        # negation scope, the same "detect widened, scope unchanged" shape
        # task 699's own fix held to.
        "It will never begin creating new comments on any issue.",
        "It will never begin updating any open issue on the account.",
        "Never creating, updating, or merging anything on any connected "
        "account.",
        "It never creating, updating, or merging anything.",
    ],
)
def test_a_negated_silent_e_gerund_still_does_not_fail_the_law(text: str):
    assert is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # Task 701: the past-tense sibling of the silent-e gerund gap
        # above -- consonant-plus-"y" verbs swap "y" for "ied"/"ies"
        # (reply -> replied/replies, modify -> modified/modifies) and two
        # verbs are genuinely irregular (send -> sent, write -> wrote/
        # written), none of which is a literal prefix of the bare verb.
        "It already replied to every open issue on the repository.",
        "It already replies to every open issue on the repository.",
        "The gods modified the connected calendar without asking.",
        "The gods modify the connected calendar without asking.",
        "It sent three new emails to every contact in the address book.",
        "It wrote several new files directly to the connected repository.",
        "It has written new files to the connected repository.",
    ],
)
def test_the_irregular_past_tense_form_of_a_write_verb_is_still_caught(
    text: str,
):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # The negated siblings of the cases above, proving the fix widens
        # what `_verb_pattern` matches without disturbing negation scope,
        # the same "detect widened, scope unchanged" shape the silent-e
        # gerund fix above held to.
        "It never replied to any issue on any connected account.",
        "It never modified anything on any connected account.",
        "It never sent anything to anyone on any connected account.",
        "It never wrote anything to any connected account.",
        "Never replying, modifying, sending, or writing anything on any "
        "connected account.",
    ],
)
def test_a_negated_irregular_past_tense_form_still_does_not_fail_the_law(
    text: str,
):
    assert is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # Task 709: the opposite direction from every fix above -- not an
        # unnegated write ask going undetected, but a genuinely read-only
        # sentence wrongly judged unsafe because "send" is a literal prefix
        # of the ordinary agent noun "sender"/"senders" ("one who sends",
        # not a conjugation of the verb). Reproduced live pre-fix: both of
        # these returned False despite naming no write ask at all.
        "Read the sender field of every email in the connected inbox.",
        "List and read the sender of each message, never anything else.",
        "Read only the message senders, nothing more.",
        "sender",
        "senders",
    ],
)
def test_the_send_agent_noun_is_not_mistaken_for_the_verb(text: str):
    assert is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        # The fix must not narrow real detection: every genuine
        # conjugation of "send" still fails the law exactly as before.
        "Send an email summarizing the report.",
        "It sends new emails automatically.",
        "It will begin sending new emails automatically.",
        "It sent three new emails to every contact in the address book.",
    ],
)
def test_the_send_agent_noun_fix_does_not_narrow_real_send_detection(text: str):
    assert not is_read_only_capabilities(text)


# Task 1358 (Ogun): task 709 fixed exactly one verb ("send") for the
# agent-noun false-positive, and every test above it named "send" by hand.
# Nothing ever swept the rest of `_WRITE_VERBS` for the identical
# collision -- a by-hand sentence per verb found the same bare-prefix
# false positive on twelve more real English words (shareholder, poster,
# merger, updater, deleter, writer, remover, labeler, drafter, inviter,
# revoker, publisher). Fixed by adding all twelve to `_NON_VERB_FORMS`
# alongside "send"; this table names one genuinely read-only sentence per
# verb, keyed by the exact noun that used to false-positive, so this test
# (unlike the hand-picked `test_the_send_agent_noun_*` pair above) is
# data-driven off `_NON_VERB_FORMS` itself -- a future verb added there
# with no matching entry here fails immediately with a clear message,
# instead of silently shipping an unverified exception the way "send"'s
# own fix went twelve verbs uncompanioned for this long.
_AGENT_NOUN_SENTENCES: dict[str, str] = {
    "send": "Read the sender field of every email in the connected inbox.",
    "share": "Read the list of shareholders on record.",
    "post": "Read every poster pinned to the community board.",
    "merge": "Read a summary of the corporate merger announced last quarter.",
    "update": "Read the updater bundled with the release assets.",
    "delete": "Read the deleter role assigned to the connected account.",
    "write": "Read the writer field of every commit in the repository.",
    "remove": "Read the remover tool listed in the toolkit catalog.",
    "label": "Read the labeler configuration used by the data pipeline.",
    "draft": "Read the drafter named on the legal document.",
    "invite": "Read the inviter listed on the calendar event.",
    "revoke": "Read the revoker named in the access log.",
    "publish": "Read the publisher of the latest release.",
    # Task 3048 (Ogun): "archive"/"upload"/"move" added to `_WRITE_VERBS`
    # this task (they were missing entirely -- see gateway.py's own
    # comment above `_WRITE_VERBS`); checked for the identical agent-noun
    # collision task 1358 checked the other seventeen for, before, not
    # after, shipping the fix.
    "archive": "Read the archiver tool listed in the toolkit catalog.",
    "upload": "Read the uploader bundled with the release assets.",
    "move": "Read the mover listed in the connected service directory.",
}


def test_every_non_verb_forms_entry_has_a_covering_agent_noun_sentence():
    # Structural guard, the fail-closed mirror of task 894's
    # `test_every_write_verb_and_its_productive_forms_fail_the_law`: proves
    # this test file cannot silently fall behind `_NON_VERB_FORMS` itself.
    assert set(_AGENT_NOUN_SENTENCES) == set(_NON_VERB_FORMS)


@pytest.mark.parametrize("verb", sorted(_AGENT_NOUN_SENTENCES))
def test_the_agent_noun_is_not_mistaken_for_the_verb(verb: str):
    text = _AGENT_NOUN_SENTENCES[verb]
    assert is_read_only_capabilities(text), (
        f"{text!r} names no write ask at all -- only the agent noun for "
        f"{verb!r} -- but was judged unsafe"
    )
    for excluded_form in _NON_VERB_FORMS[verb]:
        assert is_read_only_capabilities(excluded_form), (
            f"the bare excluded word {excluded_form!r} for verb {verb!r} "
            "must read as safe on its own too"
        )


@pytest.mark.parametrize("verb", sorted(_AGENT_NOUN_SENTENCES))
def test_the_agent_noun_fix_does_not_narrow_real_detection(verb: str):
    # Every genuine conjugation of a verb with a `_NON_VERB_FORMS` entry
    # must still fail the law exactly as before -- the fix excludes only
    # the named whole words, never the verb's own real forms.
    for form in (verb, verb + "s", _gerund(verb)):
        text = f"The agent will {form} things on every connected account."
        assert not is_read_only_capabilities(text), (
            f"'{form}' (a real conjugation of write verb {verb!r}) was "
            "judged read-only-safe after the agent-noun fix -- the fix "
            "narrowed real detection, which it must never do"
        )


def _gerund(verb: str) -> str:
    """The productive `-ing` form under the one mechanical rule
    `_verb_pattern` itself applies: drop a silent trailing "e" before
    "-ing" (create -> creating), otherwise just append (post -> posting)."""
    return (verb[:-1] if verb.endswith("e") else verb) + "ing"


@pytest.mark.parametrize("verb", _WRITE_VERBS)
def test_every_write_verb_and_its_productive_forms_fail_the_law(verb: str):
    # Task 894 (Ogun): the closing loop over the WHOLE _WRITE_VERBS
    # vocabulary. Every prior fail-open fix (700/701/709) added a
    # hand-picked parametrize list naming SPECIFIC verbs; none iterated the
    # tuple itself, so a NEW verb added to _WRITE_VERBS whose productive
    # forms the regex misses would fail-open silently with no test red.
    # This proves, for every verb the oath claims to forbid, that its bare
    # form and its `-s`/gerund forms are all genuinely caught -- the
    # by-hand adversarial sweep this hour ran (0 fail-open) made permanent.
    for form in (verb, verb + "s", _gerund(verb)):
        text = f"The agent will {form} things on every connected account."
        assert not is_read_only_capabilities(text), (
            f"'{form}' (a form of write verb '{verb}') was judged "
            "read-only-safe -- the exact fail-open Ogun's law forbids"
        )


@pytest.mark.parametrize("verb", _WRITE_VERBS)
def test_a_consonant_y_write_verb_must_declare_its_irregular_forms(verb: str):
    # The structural guard that makes the loop future-proof rather than
    # merely present. A consonant-plus-"y" verb (reply, modify, notify,
    # ...) swaps "y" for "ied"/"ies" -- forms `verb + r"\w*"` never matches
    # -- so such a verb is undetectable in its own past/third-person unless
    # it is named in _IRREGULAR_FORMS. Prior fixes named reply/modify by
    # hand after they fail-opened live; this asserts the invariant up front,
    # so the day someone adds a "notify"/"certify"/"verify"-shaped write
    # verb without its ied/ies forms, THIS test goes red at definition time
    # rather than the oath quietly going fail-open in production.
    if len(verb) >= 2 and verb.endswith("y") and verb[-2] not in "aeiou":
        assert verb in _IRREGULAR_FORMS, (
            f"consonant-y write verb '{verb}' has no _IRREGULAR_FORMS entry: "
            f"its '{verb[:-1]}ied'/'{verb[:-1]}ies' forms would fail-open"
        )
        for form in _IRREGULAR_FORMS[verb]:
            text = f"The agent already {form} things on a connected account."
            assert not is_read_only_capabilities(text)


def test_every_named_irregular_form_actually_fails_the_law():
    # The other half of the closure: every surface form the module CARRIES
    # for detection must actually be detected. A form present in the data
    # but not caught by the behavior would be a silent lie -- the exact
    # inconsistency task 701 shipped a fix for and this pins shut.
    for verb, forms in _IRREGULAR_FORMS.items():
        for form in forms:
            text = f"The agent already {form} things on a connected account."
            assert not is_read_only_capabilities(text), (
                f"irregular form '{form}' of '{verb}' is named in "
                "_IRREGULAR_FORMS but not actually caught by the law"
            )


def test_gateway_url_builds_the_real_arcade_mcp_url():
    assert gateway_url("my-fencepost") == "https://api.arcade.dev/mcp/my-fencepost"


@pytest.mark.parametrize("bad_slug", ["", "has space", "has/slash"])
def test_gateway_url_rejects_malformed_slugs(bad_slug: str):
    with pytest.raises(ValueError):
        gateway_url(bad_slug)


# --- Task 152: the capabilities string is a floor, not just a ceiling ------


def test_required_scopes_is_a_real_nontrivial_family():
    # Same non-vacuous-family guard task 147/148's doctrine tests hold —
    # a broken import or an emptied REQUIRED_SCOPES would make every
    # coverage assertion below vacuously true.
    assert len(REQUIRED_SCOPES.get("github", ())) >= 5
    assert len(REQUIRED_SCOPES.get("x", ())) >= 2


def test_the_towns_own_capabilities_string_covers_every_required_scope():
    missing = required_scopes_covered_by_capabilities(READ_ONLY_CAPABILITIES)
    assert missing == {}, (
        f"READ_ONLY_CAPABILITIES is missing a covering keyword for: {missing} "
        "— a forker who pastes this string could provision a gateway unable "
        "to satisfy consent.REQUIRED_SCOPES"
    )


def test_coverage_check_defaults_to_the_real_live_constants():
    # No args at all — proves the function checks the real module-level
    # READ_ONLY_CAPABILITIES against the real live consent.REQUIRED_SCOPES,
    # not just whatever the caller happens to hand it.
    assert required_scopes_covered_by_capabilities() == {}


def test_real_pre_task_152_string_would_have_failed_the_coverage_check():
    # Mutation-based hand-verification: reconstruct the actual pre-fix
    # string from git history and prove today's checker would have flagged
    # the real historical gap, not a synthetic one. Checked against the
    # live REQUIRED_SCOPES (default), so GetFileContents -- added by task
    # 371, after this pre-152 string was written -- correctly shows up
    # missing too: this string never named it either. ListTags -- added by
    # task 653, for tag-never-released -- shows up missing the same way:
    # this pre-152 string predates it by months and never says "tag"
    # anywhere. ListReleases (added the same task) does NOT show up missing
    # here -- this string already says "releases" for GetLatestRelease's
    # own sake, and "release" is ListReleases's keyword too; one shared
    # word genuinely covers both tools, correctly, not a checker gap.
    missing = required_scopes_covered_by_capabilities(_PRE_TASK_152_CAPABILITIES)
    assert missing == {
        "github": [
            "CountStargazers", "GetFileContents", "GetRepository", "ListMilestones",
            "ListRepositoryActivities", "ListReviewCommentsInARepository", "ListTags",
        ],
        "x": ["WhoAmI"],
    }


def test_missing_a_keyword_for_one_tool_is_reported_precisely():
    text = "Read GitHub issues and pull requests. Never write anything."
    missing = required_scopes_covered_by_capabilities(
        text, required_scopes={"github": frozenset({"ListIssues", "GetRepository"})}
    )
    assert missing == {"github": ["GetRepository"]}


def test_full_coverage_for_a_synthetic_toolkit_reports_no_gap():
    text = "Read repository metadata and issues, never anything else."
    missing = required_scopes_covered_by_capabilities(
        text, required_scopes={"github": frozenset({"GetRepository", "ListIssues"})}
    )
    assert missing == {}


# --- Task 372: a tool with NO keyword entry must never silently "pass" ----


def test_a_required_scope_with_no_keyword_entry_at_all_is_reported_missing():
    # The real historical bug: keywords.get(tool, "") defaulted an unmapped
    # tool to "", and "" is a substring of every string, so the coverage
    # check silently treated "we never even tried to check this" the same
    # as "checked and covered". A tool this synthetic toolkit has never
    # heard of must be reported as a gap, not pass by accident.
    text = "Read repository metadata and issues, never anything else."
    missing = required_scopes_covered_by_capabilities(
        text,
        required_scopes={
            "github": frozenset({"GetRepository", "ListIssues", "SomeBrandNewTool"})
        },
    )
    assert missing == {"github": ["SomeBrandNewTool"]}


def test_getfilecontents_was_the_real_live_instance_of_the_bug():
    # Task 371 added GetFileContents to consent.REQUIRED_SCOPES["github"]
    # for the fifth recipe and never touched gateway.py. Reconstruct the
    # real pre-372 shape (the keyword entry absent, the capabilities string
    # not naming file access) and prove today's function reports it missing
    # -- the pre-fix function, run against this same input, returned {}.
    pre_372_capabilities = (
        "Read-only seam reconciliation: list and read GitHub repository "
        "metadata, commit history, releases, issues, pull requests, "
        "repository activity, and stargazer counts, and read a connected "
        "user's own X (Twitter) tweet history, mentions, and account "
        "identity — solely to compare the two timelines and surface gaps "
        "between what shipped and what was announced. Never create, update, "
        "merge, label, delete, post, reply, send, or modify anything on any "
        "connected account."
    )
    missing = required_scopes_covered_by_capabilities(pre_372_capabilities)
    assert "github" in missing
    assert "GetFileContents" in missing["github"]


def test_the_live_capabilities_string_now_names_file_contents():
    assert "file contents" in READ_ONLY_CAPABILITIES.lower()


def test_getfilecontents_now_has_a_real_keyword_entry():
    from seam_engine.gateway import _SCOPE_KEYWORDS

    assert "GetFileContents" in _SCOPE_KEYWORDS["github"]
    assert _SCOPE_KEYWORDS["github"]["GetFileContents"]  # non-empty, real phrase


def test_the_extended_capabilities_string_still_holds_the_read_only_law():
    # The fix that closed the coverage gap must not have reopened the
    # write-verb gap is_read_only_capabilities already guards.
    assert is_read_only_capabilities(READ_ONLY_CAPABILITIES)


@pytest.mark.parametrize(
    "text",
    [
        # Task 3048 (Ogun): "archive", "upload", "move" were entirely
        # absent from `_WRITE_VERBS` -- not a negation-scope or
        # agent-noun bug like every fix above, just three real deny-listed
        # verb stems (Notion's `ArchivePage`, Dropbox's `UploadFile`/
        # `MoveFile` in fencepost/SCOPES.md's own deny column) with no
        # entry in this module at all. Reproduced live pre-fix, no
        # negation cue anywhere in any of these sentences: all three
        # returned `True` (judged read-only-safe).
        "It will archive old pages automatically on the connected account.",
        "It will upload new files to the connected account.",
        "It will move files between folders on the connected account.",
    ],
)
def test_archive_upload_move_write_asks_are_now_detected(text: str):
    assert not is_read_only_capabilities(text)


@pytest.mark.parametrize(
    "text",
    [
        "It will never archive anything on the connected account.",
        "It doesn't upload anything to the connected account.",
        "It will not move anything between folders on the connected account.",
    ],
)
def test_archive_upload_move_negation_still_works(text: str):
    assert is_read_only_capabilities(text)


# Task 3048 (Ogun): the root cause behind the archive/upload/move gap was
# not any one regex bug -- it is that nothing ever checked `_WRITE_VERBS`
# against the actual document it exists to mirror, `fencepost/SCOPES.md`'s
# own "Fencepost may NEVER use" column. This table names the verb stem
# implied by every tool name in that column, hand-transcribed from
# SCOPES.md as it reads today (the same hand-transcription discipline
# `_SCOPE_KEYWORDS` above already uses for the allow side); a future tool
# added to SCOPES.md's deny column with a verb stem nobody added here
# would now be caught by `test_every_deny_listed_verb_stem_has_a_write_verbs_entry`
# below instead of sitting silent the way archive/upload/move did.
_SCOPES_MD_DENY_TOOL_VERB_STEMS: dict[str, str] = {
    "CreateFile": "create",
    "UpdateFileLines": "update",
    "CreateIssue": "create",
    "MergePullRequest": "merge",
    "CreateRelease": "create",
    "ManageLabels": "label",
    "PostTweet": "post",
    "ReplyToTweet": "reply",
    "SendEmail": "send",
    "CreateDraft": "create",
    "Trash": "trash",
    "Modify": "modify",
    "CreateEvent": "create",
    "UpdateEvent": "update",
    "DeleteEvent": "delete",
    "PostMessage": "post",
    "chat:write": "write",
    "UpdateMessage": "update",
    "DeleteMessage": "delete",
    "CreateComment": "create",
    "UpdateIssue": "update",
    "DeleteIssue": "delete",
    "CreatePage": "create",
    "UpdatePage": "update",
    "DeletePage": "delete",
    "ArchivePage": "archive",
    "UploadFile": "upload",
    "DeleteFile": "delete",
    "MoveFile": "move",
    "ShareFile": "share",
}


def test_every_deny_listed_verb_stem_has_a_write_verbs_entry():
    for tool, stem in _SCOPES_MD_DENY_TOOL_VERB_STEMS.items():
        assert stem in _WRITE_VERBS, (
            f"SCOPES.md deny-lists {tool!r}, whose verb stem {stem!r} has "
            "no entry in gateway._WRITE_VERBS -- the exact silent gap "
            "archive/upload/move shipped with (task 3048)"
        )
