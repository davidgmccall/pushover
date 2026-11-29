#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export GIT_PAGER=cat PAGER=cat
run() { printf '\n\033[7m%s\033[0m\n' "$*"; "$@"; }
run python3 -m coverage erase --rcfile=.coveragerc
run python3 -m coverage run --rcfile=.coveragerc -m unittest discover -s tests -v
run python3 -m coverage report --rcfile=.coveragerc -m
run python3 -m coverage html --rcfile=.coveragerc

run python3 benchmarks/benchmark_pushover.py
run xdg-open htmlcov/index.html
