#!/usr/bin/env bash
# Read-only Git/security checks; tests create normal local coverage reports.
set -uo pipefail
export GIT_PAGER=cat PAGER=cat
umask 077

PUSHOVER_REPO="${PUSHOVER_REPO:-$HOME/bin/all/pushover}"
FRAME_REPO="${FRAME_REPO:-$HOME/bin/all/picture-frame}"
HOLIDAY_REPO="${HOLIDAY_REPO:-$HOME/bin/pi/holiday_display}"
AUDIT="${AUDIT:-$HOME/.cache/picture-frame-audit/bin}"
GITLEAKS="${GITLEAKS:-$HOME/.local/bin/gitleaks}"
PYTHON="${PYTHON:-python3}"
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
        printf 'FAIL (exit status %s)\n' "$status"
        FAILED=1
    fi
    return "$status"
}

scan_source() (
    local snapshot
    snapshot="$(mktemp -d)" || exit 1
    trap 'rm -rf -- "$snapshot"' EXIT
    git ls-files -z --cached --others --exclude-standard |
        tar --null -T - -cf - |
        tar -xf - -C "$snapshot" || exit 1
    "$GITLEAKS" dir --redact=100 --no-banner "$snapshot"
)

python_tests() {
    "$PYTHON" -m coverage erase &&
        "$@" "$PYTHON" -m coverage run --branch -m unittest discover -s tests -q &&
        "$PYTHON" -m coverage report -m --fail-under=100 &&
        "$PYTHON" -m coverage html
}

js_checks() (
    cd webserver || exit 1
    npm audit
)

if [[ ! -f "$PUSHOVER_REPO/pushover.py" ]]; then
    printf 'FAIL: Pushover backend source missing: %s\n' "$PUSHOVER_REPO/pushover.py" >&2
    exit 1
fi
export PUSHOVER_TEST_SOURCE="$PUSHOVER_REPO/pushover.py"

for project in pushover picture-frame holiday_display; do
    case "$project" in
        pushover) repo="$PUSHOVER_REPO" ;;
        picture-frame) repo="$FRAME_REPO" ;;
        holiday_display) repo="$HOLIDAY_REPO" ;;
    esac
    printf '\n\033[7m REPOSITORY: %s \033[0m\n' "$repo"
    if ! cd "$repo" || ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        printf 'FAIL: Cannot enter Git working tree\n' >&2
        FAILED=1
        continue
    fi
    if [[ "$project" == holiday_display ]]; then
        run_check 'Python tests and coverage' python_tests xvfb-run -a
    else
        run_check 'Python tests and coverage' python_tests
    fi
    if [[ "$project" == picture-frame ]]; then
        run_check 'JavaScript tests and coverage' bash webserver/coverage.bash
        run_check 'JavaScript dependency audit' js_checks
    fi
    run_check 'Bandit security scan' "$AUDIT/bandit" -r . \
        -x ./tests,./benchmarks,./htmlcov,./webserver/node_modules
    run_check 'Gitleaks history (reviewed fingerprints respected)' \
        "$GITLEAKS" git --redact=100 --no-banner --log-opts='--all' .
    run_check 'Gitleaks current source' scan_source
    run_check 'Unstaged whitespace' git diff --check
    run_check 'Staged whitespace' git diff --cached --check
    run_check 'Git status (review manually)' git status --short --untracked-files=all
    printf '\n'
done

python_audit() {
    local executable purelib
    executable="$("$PYTHON" -c 'import sys; print(sys.executable)')" || return 1
    purelib="$("$PYTHON" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')" || return 1
    PIPAPI_PYTHON_LOCATION="$executable" "$AUDIT/pip-audit" --path "$purelib"
}
run_check 'Shared Python dependency audit' python_audit

printf '\n\033[7m FINAL VERIFICATION RESULT \033[0m\n'
if (( FAILED )); then
    printf 'FAIL: One or more automated checks failed. Review the output above.\n'
else
    printf 'PASS: All automated checks succeeded. Review Git status and manual startup checks before release.\n'
fi
exit "$FAILED"
