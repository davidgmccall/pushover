#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export GIT_PAGER=cat PAGER=cat
run() { printf '\n\033[7m%s\033[0m\n' "$*"; "$@"; }
run python -m coverage erase
run python -m coverage run -m unittest discover -s tests -v
run python -m coverage html
run python -m coverage xml
run python -m coverage report --fail-under=100
run python -m bandit -f screen pushover.py
