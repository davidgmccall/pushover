#!/usr/bin/env bash
# Regression only: no installs, production launches, Git mutations or security scans.
set -uo pipefail
export GIT_PAGER=cat PAGER=cat
umask 077

PUSHOVER_REPO="${PUSHOVER_REPO:-$HOME/bin/all/pushover}"
FRAME_REPO="${FRAME_REPO:-$HOME/bin/all/picture-frame}"
HOLIDAY_REPO="${HOLIDAY_REPO:-$HOME/bin/pi/holiday_display}"
PYTHON="${PYTHON:-python3}"
PYTHON="$(command -v "$PYTHON")" || exit 1
# Keep the selected interpreter's venv path; do not resolve its symlink.
if [[ "$PYTHON" != /* ]]; then PYTHON="$PWD/$PYTHON"; fi
export PYTHON
# Resolve repository paths before changing directories, including symlinks.
for var in PUSHOVER_REPO FRAME_REPO HOLIDAY_REPO; do
    resolved="$(realpath -e -- "${!var}")" || exit 1
    printf -v "$var" '%s' "$resolved"
done
for var in "${!PUSHOVER_@}"; do
    [[ "$var" == PUSHOVER_REPO ]] || unset "$var"
done
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE COVERAGE_FILE COVERAGE_PROCESS_START COVERAGE_RCFILE

work="$(mktemp -d)" || exit 1
trap 'rm -rf -- "$work"' EXIT
FAILED=0

run_check() {
    local label="$1" status
    shift
    printf '\n\033[7m %s \033[0m\n' "$label"
    "$@"
    status=$?
    if (( status == 0 )); then
        printf 'PASS (exit status 0)\n'
    else
        printf 'FAIL (exit status %s)\n' "$status" >&2
        FAILED=1
    fi
    return "$status"
}

installed_source() (
    cd "$work" || exit 1
    "$PYTHON" -I - "$PUSHOVER_REPO" <<'PY'
import importlib.metadata as metadata
import importlib.util
import json
from pathlib import Path
import site
import sys
import sysconfig
import tomllib

repo = Path(sys.argv[1]).resolve(strict=True)
expected = (repo / 'pushover.py').resolve(strict=True)
with (repo / 'pyproject.toml').open('rb') as stream:
    version = tomllib.load(stream)['project']['version']
locations = set(site.getsitepackages()) | {site.getusersitepackages(), sysconfig.get_path('purelib'), sysconfig.get_path('platlib')}
for location in locations:
    legacy = Path(location) / 'local-pushover.pth'
    if legacy.is_file() or legacy.is_symlink():
        raise SystemExit(f'Legacy path still active or present: {legacy}')
dist = metadata.distribution('dgm-pushover')
if dist.version != version:
    raise SystemExit(f'Expected distribution {version}, found {dist.version}')
direct = json.loads(dist.read_text('direct_url.json') or '{}')
if direct.get('dir_info', {}).get('editable') is not True:
    raise SystemExit('Expected editable dgm-pushover installation')
spec = importlib.util.find_spec('pushover')
if spec is None or not spec.origin or Path(spec.origin).resolve() != expected:
    raise SystemExit('Installed Pushover does not resolve to expected checkout')
print(expected)
PY
)

# Tests use their own synthetic credentials and transport mocks. Give every
# Python suite an additional temporary home and invalid explicit config path.
python_tests() (
    local label="$1" minimum="$2" logfile testhome count
    shift 2
    logfile="$work/$label.log"
    testhome="$work/$label-home"
    mkdir -p "$testhome" || exit 1
    export HOME="$testhome" XDG_STATE_HOME="$testhome/state" XDG_CONFIG_HOME="$testhome/config" XDG_CACHE_HOME="$testhome/cache" XDG_DATA_HOME="$testhome/data"
    export PUSHOVER_CONFIG_FILE="$testhome/no-production-credentials.py" PUSHOVER_STORAGE=disabled
    # Coverage reports remain in the project, just as in the existing scripts.
    "$PYTHON" -m coverage erase || exit 1
    "$@" "$PYTHON" -m coverage run --branch -m unittest discover -s tests -q 2>&1 | tee "$logfile" || exit 1
    count="$(awk '/^Ran [0-9]+ tests? in / {n=$2} END {print n}' "$logfile")"
    if [[ ! "$count" =~ ^[0-9]+$ ]] || (( count < minimum )); then
        printf 'ERROR: Expected at least %s tests, got %s.\n' "$minimum" "${count:-unknown}" >&2
        exit 1
    fi
    if ! grep -qx 'OK' "$logfile" || grep -Eq '^OK \(' "$logfile"; then
        printf 'ERROR: Test suite did not finish with an unqualified OK (no skips or expected failures).\n' >&2
        exit 1
    fi
    printf 'PASS: %s tests; no skips or expected failures.\n' "$count"
    "$PYTHON" -m coverage report -m --fail-under=100 &&
        "$PYTHON" -m coverage html &&
        "$PYTHON" -m coverage xml
)

js_tests() (
    cd webserver || exit 1
    node -e 'require.resolve("express")' >/dev/null || {
        printf 'ERROR: Run npm ci in webserver before the regression.\n' >&2
        exit 1
    }
    bash coverage.bash 2>&1 | tee "$work/javascript.log" || exit 1
    # Node TAP or spec reporter (both formats include these counters).
    "$PYTHON" - "$work/javascript.log" <<'PY'
from pathlib import Path
import re
import sys
text = Path(sys.argv[1]).read_text()
counts = {}
for line in text.splitlines():
    match = re.fullmatch(r'(?:#|ℹ)\s+(tests|pass|fail|cancelled|skipped|todo)\s+(\d+)\s*', line)
    if match:
        counts[match[1]] = int(match[2])
if set(counts) != {'tests', 'pass', 'fail', 'cancelled', 'skipped', 'todo'}:
    raise SystemExit('Cannot verify Node test counters')
if counts['tests'] < 21 or counts['tests'] != counts['pass'] or any(counts[x] for x in ('fail', 'cancelled', 'skipped', 'todo')):
    raise SystemExit(f'Unexpected Node test counters: {counts}')
print(f"PASS: {counts['pass']} JavaScript tests; no skips or failures.")
PY
)

printf '\n\033[7m Installed Pushover preflight \033[0m\n'
if ! source_path="$(installed_source)"; then
    printf 'FAIL: Installed Pushover preflight; no regressions started.\n' >&2
    exit 1
fi
export PUSHOVER_TEST_SOURCE="$source_path"
printf 'PASS: Installed source: %s\n' "$PUSHOVER_TEST_SOURCE"

for project in pushover picture-frame holiday_display; do
    case "$project" in
        pushover) repo="$PUSHOVER_REPO" ;;
        picture-frame) repo="$FRAME_REPO" ;;
        holiday_display) repo="$HOLIDAY_REPO" ;;
    esac
    printf '\n\033[7m REPOSITORY: %s \033[0m\n' "$repo"
    if ! cd "$repo" || [[ ! -d tests || ! -f .coveragerc ]]; then
        printf 'FAIL: Missing project test directory or coverage configuration.\n' >&2
        FAILED=1
        continue
    fi
    case "$project" in
        pushover)
            run_check 'Pushover Python regression and coverage' python_tests pushover 43
            ;;
        picture-frame)
            run_check 'Installed Pushover / picture-frame offline probe' "$PYTHON" -I documentation/verify-pushover-16f.py "$PUSHOVER_REPO"
            run_check 'Picture-frame Python regression and coverage' python_tests frame 385
            run_check 'Picture-frame JavaScript regression and coverage' js_tests
            ;;
        holiday_display)
            run_check 'Installed Pushover / Holiday_display offline probe' "$PYTHON" -I documentation/verify-pushover-16g.py "$PUSHOVER_REPO"
            run_check 'Holiday_display Python regression and coverage' python_tests holiday 855 xvfb-run -a
            ;;
    esac
done
printf '\n\033[7m FINAL PHASE 16h.1 REGRESSION RESULT \033[0m\n'
if (( FAILED )); then
    printf 'FAIL: One or more regression checks failed. Review output above.\n' >&2
else
    printf 'PASS: Installed Pushover integration and all regression/coverage checks passed.\n'
fi
exit "$FAILED"
