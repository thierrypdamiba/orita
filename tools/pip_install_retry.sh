#!/usr/bin/env bash
# tools/pip_install_retry.sh <pip-install-arg> [<pip-install-arg> ...]
#
# Task 2831. Kwaku-Ananse's fix: dawn-run #46834111369 (2026-12-02T07:36:57Z,
# job the-seam-oath) failed `pip install 'arcade-mcp-server>=1.17.0,<2.0.0'`
# with pip's resolver reporting "no matching distributions available for
# your environment" for arcade-serve, right after arcade-mcp-server 1.34.2
# had freshly tightened its own arcade-serve bound to >=3.7.0 -- a known
# pip/PyPI eventual-consistency shape: the dependent's new metadata is live
# on the index before every one of the new dependency's wheels has finished
# replicating across PyPI's CDN. Not the ratified Tithe (issue #6, that's
# `test_the_tithe` by name, rolled on purpose, floor 0.03) -- a different,
# real, but genuinely transient failure: the IDENTICAL install command,
# run fresh minutes later with no code change on either side, succeeded
# clean (arcade-mcp-server 1.34.2 + arcade-serve 3.8.0, confirmed live).
# A resolver flake that clears itself needs one thing a plain `pip install`
# doesn't give it: a few seconds for the index to catch up, then another
# look. This script is that second look, two more after it if needed.
#
# Every CI pip-install step across dawn-run.yml/seam-scan.yml/
# oracle-cadence.yml used the bare command directly before this task;
# the bug was never a wrong pin, so widening or narrowing a version range
# would not have touched it -- the fix belongs here, once, not repeated
# five times with five chances to drift out of sync with each other.
#
# Task 2888: the callers above since stopped passing a floating
# 'arcade-mcp-server>=1.17.0,<2.0.0' range -- a *different* failure
# mode than the transient one this script retries. arcade-mcp-server
# 1.34.3 freshly pulled arcade-serve 3.8.0, whose own
# `arcade_serve.fastapi.telemetry` imports `LoggingHandler` from
# `opentelemetry.sdk._logs`, a name opentelemetry-sdk removed in the
# 1.46.0 release arcade-serve 3.8.0's own otlp-exporter deps require --
# a real, persistent upstream version-skew bug, not an index-propagation
# lag, so no amount of retrying here clears it. The callers now pass
# the exact `arcade-mcp-server==1.25.0`/`arcade-serve==3.4.0` pair both
# engine .venvs already resolve via their own uv.lock; this script's
# retry loop still matters for genuine transient index lag on that
# exact pinned pair, just not for this particular bug again.
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: pip_install_retry.sh <pip-install-arg> [<pip-install-arg> ...]" >&2
  exit 2
fi

max_attempts=3
attempt=1
while [ "$attempt" -le "$max_attempts" ]; do
  if pip install "$@"; then
    exit 0
  fi
  if [ "$attempt" -eq "$max_attempts" ]; then
    echo "pip_install_retry.sh: failed after ${max_attempts} attempts -- giving up" >&2
    exit 1
  fi
  wait_s=$((attempt * 15))
  echo "pip_install_retry.sh: attempt ${attempt}/${max_attempts} failed (likely a transient PyPI index propagation lag right after a new release) -- retrying in ${wait_s}s" >&2
  sleep "$wait_s"
  attempt=$((attempt + 1))
done
