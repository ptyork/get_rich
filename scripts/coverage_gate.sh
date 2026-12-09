#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   scripts/coverage_gate.sh [FAIL_UNDER]
#
# Behavior:
# 1) Runs pytest with normal coverage reporting (includes key_reader.py output).
# 2) Applies a quality gate using coverage report with key_reader.py,
#    cli.py, and demo modules omitted.

FAIL_UNDER="${1:-65}"

cd "$(dirname "$0")/.."

echo "[coverage] running full pytest coverage report (includes key_reader.py)"
uv run pytest

echo
echo "[coverage] enforcing gate with key_reader.py excluded (fail-under=${FAIL_UNDER})"
uv run coverage report \
	--omit='src/get_rich/key_reader.py,src/get_rich/cli.py,src/get_rich/*/*_demos.py' \
	--fail-under="${FAIL_UNDER}"
