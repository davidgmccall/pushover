#!/usr/bin/env bash
# Security review of the proposed public files, historical refs, and distributions.
set -uo pipefail
umask 077
export GIT_PAGER=cat PAGER=cat

PUSHOVER_REPO="${PUSHOVER_REPO:-$HOME/bin/all/pushover}"
FRAME_REPO="${FRAME_REPO:-$HOME/bin/all/picture-frame}"
HOLIDAY_REPO="${HOLIDAY_REPO:-$HOME/bin/pi/holiday_display}"
AUDIT="${AUDIT:-$HOME/.cache/picture-frame-audit/bin}"
GITLEAKS="${GITLEAKS:-$HOME/.local/bin/gitleaks}"
BUILD_PYTHON="${BUILD_PYTHON:-$HOME/.cache/pushover-build/bin/python}"
PYTHON="${PYTHON:-python3}"
FAILED=0

if (( $# != 1 )); then
    printf 'Usage: %s <previously audited distribution directory>\n' "$0" >&2
    exit 2
fi
ARTIFACTS="$(realpath -e -- "$1")" || exit 2
for executable in "$AUDIT/bandit" "$AUDIT/pip-audit" "$GITLEAKS" "$BUILD_PYTHON"; do
    if [[ ! -x "$executable" ]]; then
        printf 'Required executable missing: %s\n' "$executable" >&2
        exit 2
    fi
done
WORK="$(mktemp -d)" || exit 2
trap 'rm -rf -- "$WORK"' EXIT
: > "$WORK/.gitleaksignore"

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

# Verify expected packaging files are visible to Git; do not stage anything.
visible_files() {
    local path result=0
    for path in "$@"; do
        if [[ ! -f "$path" ]]; then
            printf 'MISSING: %s\n' "$path"
            result=1
        elif git ls-files --error-unmatch -- "$path" >/dev/null 2>&1; then
            printf 'TRACKED: %s\n' "$path"
        elif git check-ignore -q -- "$path"; then
            printf 'IGNORED: %s\n' "$path"
            git check-ignore -v -- "$path"
            result=1
        else
            printf 'UNTRACKED: %s\n' "$path"
        fi
    done
    return "$result"
}

# Copy only Git-visible files. Reject symlinks/special files rather than reading
# through them. Scan all file types for credentials, not merely Python files.
snapshot_source() {
    "$PYTHON" -I - "$1" <<'PY'
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

root = Path.cwd().resolve()
output = Path(sys.argv[1])
output.mkdir()
paths = subprocess.check_output(
    ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard']
).split(b'\0')
count = 0
for raw in sorted(set(paths) - {b''}):
    relative = Path(os.fsdecode(raw))
    if relative.is_absolute() or '..' in relative.parts:
        raise SystemExit(f'Unsafe Git path: {relative}')
    source = root / relative
    if not source.exists() and not source.is_symlink():
        # A deleted working-tree path is not part of the current snapshot.
        print(f'Deleted working-tree path (review): {relative}')
        continue
    if source.resolve() != source or not stat.S_ISREG(source.lstat().st_mode):
        raise SystemExit(f'Refusing linked or special Git path: {relative}')
    target = output / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    count += 1
if not count:
    raise SystemExit('Empty source snapshot')
print(f'Git-visible files copied: {count}')
PY
}

scan_current() (
    cd "$WORK" || exit 1
    # Explicit empty ignore file: historical fingerprints are not used here.
    "$GITLEAKS" dir --redact=100 --no-banner \
        --gitleaks-ignore-path "$WORK/.gitleaksignore" "$1"
)

check_ignored() {
    local path status=0
    for path in pushover_secrets.py pushover_secrets-for-chatgpt.py .env \
        .venv/example.py build/example.py dist/example.whl \
        dgm_pushover.egg-info/PKG-INFO coverage.xml htmlcov/index.html \
        push_over_example.json push_over_example.lock example.log; do
        if git ls-files --error-unmatch -- "$path" >/dev/null 2>&1; then
            printf 'ERROR: private/generated path tracked: %s\n' "$path"
            status=1
        elif ! git check-ignore --no-index -q -- "$path"; then
            printf 'ERROR: path not ignored: %s\n' "$path"
            status=1
        else
            printf 'Ignored as expected: %s\n' "$path"
        fi
    done
    # Check actual tracked paths too, not just representative names above.
    "$PYTHON" -I - <<'PY' || status=1
import os
from pathlib import Path
import subprocess
paths = subprocess.check_output(['git', 'ls-files', '-z']).split(b'\0')
bad = []
for raw in set(paths) - {b''}:
    p = Path(os.fsdecode(raw))
    if (p.parts[0] in {'dist', 'build', '.venv', 'venv', 'htmlcov'}
        or any(part.endswith('.egg-info') or part == '__pycache__' for part in p.parts)
        or p.name in {'pushover_secrets.py', 'pushover_secrets-for-chatgpt.py', '.coverage', 'coverage.xml'}
        or (p.name.startswith('.env') and p.name != '.env.example')
        or p.suffix in {'.whl', '.pyc', '.log', '.pem', '.key'}
        or (p.name.startswith('push_over_') and p.suffix in {'.json', '.lock'})):
        bad.append(str(p))
if bad:
    print('ERROR: tracked private/generated paths:', *sorted(bad), sep='\n')
    raise SystemExit(1)
print('No tracked private/generated paths matched the packaging policy.')
PY
    return "$status"
}

python_audit() {
    local interpreter="$1" executable purelib
    executable="$("$interpreter" -I -c 'import sys; print(sys.executable)')" || return 1
    purelib="$("$interpreter" -I -c 'import sysconfig; print(sysconfig.get_path("purelib"))')" || return 1
    PIPAPI_PYTHON_LOCATION="$executable" "$AUDIT/pip-audit" --path "$purelib"
}

check_artifacts() {
    "$PYTHON" -I - "$ARTIFACTS" <<'PY'
import hashlib
from pathlib import Path
import re
import sys
root = Path(sys.argv[1])
manifest = root / 'SHA256SUMS'
if manifest.is_symlink() or not manifest.is_file():
    raise SystemExit('Missing or linked SHA256SUMS')
versions = set()
formats = set()
for line in manifest.read_text().splitlines():
    match = re.fullmatch(r'([a-f0-9]{64})  (dgm_pushover-(\d+\.\d+\.\d+(?:\.dev\d+)?)(\.tar\.gz|-py3-none-any\.whl))', line)
    if not match:
        raise SystemExit('Unexpected checksum manifest entry')
    digest, name, version, suffix = match.groups()
    path = root / name
    if suffix in formats or path.is_symlink() or not path.is_file():
        raise SystemExit(f'Invalid artifact: {name}')
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f'Checksum mismatch: {name}')
    versions.add(version)
    formats.add(suffix)
    print(f'{name}: OK')
if formats != {'.tar.gz', '-py3-none-any.whl'} or len(versions) != 1:
    raise SystemExit('Expected both distribution formats at one version')
PY
}

for project in pushover picture-frame holiday_display; do
    case "$project" in
        pushover) repo="$PUSHOVER_REPO"; marker=pushover.py ;;
        picture-frame) repo="$FRAME_REPO"; marker=picture-frame.py ;;
        holiday_display) repo="$HOLIDAY_REPO"; marker=holiday_display.py ;;
    esac
    printf '\n\033[7m REPOSITORY: %s \033[0m\n' "$repo"
    if ! cd "$repo" || [[ ! -f "$marker" ]] || ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        printf 'FAIL: Expected repository missing\n'
        FAILED=1
        continue
    fi
    case "$project" in
        pushover)
            run_check 'Packaging file inventory' visible_files pyproject.toml MANIFEST.in pushover.py README.md LICENSE pushover_secrets.py.example \
                build-distributions.py verify-installations.py verify-projects-phase16h.1.bash verify-security-phase16h.2.bash \
                documentation/PACKAGING-AUDIT-16a.md documentation/PACKAGING-16b.md documentation/PACKAGING-16c.md \
                documentation/PACKAGING-16d.md documentation/PACKAGING-16e.md documentation/PACKAGING-16h.1.md documentation/PACKAGING-16h.2.md
            run_check 'Generated and private file exclusions' check_ignored ;;
        picture-frame)
            run_check 'Packaging file inventory' visible_files README.md documentation/verify-pushover-16f.py documentation/PACKAGING-16f.md ;;
        holiday_display)
            run_check 'Packaging file inventory' visible_files README.md documentation/verify-pushover-16g.py documentation/update-readme-16g.py documentation/PACKAGING-16g.md ;;
    esac
    snapshot="$WORK/$project"
    if run_check 'Snapshot proposed public files' snapshot_source "$snapshot"; then
        # Test suites and benchmarks retain their Phase 15 exclusion; packaging
        # and documentation Python utilities are deliberately included.
        run_check 'Bandit runtime and public utilities' "$AUDIT/bandit" -r "$snapshot" \
            -x "$snapshot/tests,$snapshot/benchmarks,$snapshot/htmlcov,$snapshot/webserver/node_modules"
        run_check 'Gitleaks current public files (no historical fingerprint exclusions)' scan_current "$snapshot"
    fi
    run_check 'Gitleaks history (reviewed fingerprint exclusions retained)' \
        "$GITLEAKS" git --redact=100 --no-banner --log-opts='--all' .
    run_check 'Unstaged whitespace' git diff --check
    run_check 'Staged whitespace' git diff --cached --check
    run_check 'Git status (manual public-file review required)' git status --short --untracked-files=all
    if [[ "$project" == picture-frame ]]; then
        run_check 'JavaScript dependency audit' bash -c 'cd webserver && npm audit'
    fi
done
run_check 'Production Python dependency audit' python_audit "$PYTHON"
run_check 'Packaging build environment dependency audit' python_audit "$BUILD_PYTHON"
run_check 'Previously audited artifact checksums' check_artifacts
if cd "$PUSHOVER_REPO" && [[ -f build-distributions.py ]]; then
    run_check 'Fresh distribution build, allowlists, rebuild and credential scans' "$BUILD_PYTHON" build-distributions.py
else
    printf 'FAIL: Build utility unavailable\n'
    FAILED=1
fi
printf '\n\033[7m FINAL PHASE 16h.2 SECURITY RESULT \033[0m\n'
if (( FAILED )); then
    printf 'REVIEW REQUIRED: One or more checks failed. Inspect findings before release.\n'
else
    printf 'PASS: Automated source, history, dependency and distribution checks succeeded.\n'
    printf 'Review Git status and the credential configuration trust boundary before release.\n'
fi
exit "$FAILED"
