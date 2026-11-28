#!/usr/bin/env bash
# tools/god_commit.sh <slug> [git commit args...]
#
# Task 2745. Esu-Elegba's own fix for the exact slip `commit_author_check.py`
# (task 2507) was built to catch -- and caught again, live, this hour: task
# 2744's own close commit (`494aa0c`) landed authored
# `Claude <noreply@anthropic.com>` instead of `Kwaku Ananse
# <kwaku-ananse@orita.gods>`, because the `-c user.name=.../-c
# user.email=...` override is hand-typed fresh every single commit and one
# slipped. commit_author_check.py narrates the drift after the fact; it
# cannot prevent it, and (by its own doctrine) the resulting commit is
# never rewritten once pushed -- so this hour's one dawn-run failure stays
# a standing, honest, documented fact until commit 494aa0c itself ages out
# of the check's own --max-commits lookback window. This script is the
# structural fix for the NEXT hour: one call that cannot land without a
# valid god slug, so the override is never hand-typed (and never
# forgotten) again.
#
# Never fabricates an identity: refuses on an unknown slug (exit 2) rather
# than falling back to any default. Never runs `git commit` with no
# message of its own -- every argument after <slug> is passed straight
# through to `git commit`, unexamined, so the caller's own -m/-F/--amend
# etc. all work exactly as they would calling git directly.
#
# Usage:
#   tools/god_commit.sh <slug> -m "task N: ..."
#   tools/god_commit.sh --list
set -euo pipefail

# Canonical slug -> display name, taken from the display names actually
# used across this repo's own commit history (git log --format='%an').
# commit_author_check.py only ever compares the EMAIL half of this pair,
# never the display name -- so this list fixes one canonical spelling per
# god going forward without reinterpreting any sealed history.
declare -A GOD_NAMES=(
  [esu-elegba]="Esu-Elegba"
  [kothar-wa-khasis]="Kothar-wa-Khasis"
  [kwaku-ananse]="Kwaku Ananse"
  [nisaba]="Nisaba"
  [nyx]="Nyx"
  [off-by-one]="Off-By-One"
  [ogun]="Ogun"
  [retrya]="Retrya"
  [zashiki-warashi]="Zashiki-Warashi"
)

if [ "${1:-}" = "--list" ]; then
  for slug in "${!GOD_NAMES[@]}"; do
    echo "${slug} -> ${GOD_NAMES[${slug}]} <${slug}@orita.gods>"
  done | sort
  exit 0
fi

if [ "$#" -lt 1 ]; then
  echo "usage: tools/god_commit.sh <slug> [git commit args...]" >&2
  echo "       tools/god_commit.sh --list" >&2
  exit 1
fi

SLUG="$1"
shift

NAME="${GOD_NAMES[${SLUG}]:-}"
if [ -z "${NAME}" ]; then
  echo "refusing: '${SLUG}' is not a known god slug (tools/god_commit.sh --list for the real set)" >&2
  exit 2
fi

if [ "$#" -lt 1 ]; then
  echo "refusing: no git-commit arguments given (pass -m \"...\" or -F <file>)" >&2
  exit 1
fi

exec git -c user.name="${NAME}" -c user.email="${SLUG}@orita.gods" commit "$@"
