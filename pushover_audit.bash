#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export GIT_PAGER=cat PAGER=cat
run() { printf '\n\033[7m%s\033[0m\n' "$*"; "$@"; }
audit_bin=${PUSHOVER_AUDIT_BIN:-$HOME/.cache/picture-frame-audit/bin}
for tool in bandit pip-audit; do
    if [[ ! -x "$audit_bin/$tool" ]]; then
        printf 'Missing audit tool: %s/%s\n' "$audit_bin" "$tool" >&2
        exit 2
    fi
done
if ! command -v gitleaks >/dev/null; then
    printf 'Missing gitleaks (install a version supporting the git and dir subcommands).\n' >&2
    exit 2
fi
status=0
run "$audit_bin/bandit" -f screen pushover.py || status=1
python_location=$(python3 -c 'import sys; print(sys.executable)')
package_path=$(python3 -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
run env PIPAPI_PYTHON_LOCATION="$python_location" "$audit_bin/pip-audit" --path "$package_path" || status=1
# Resolve the repository before invoking the scanner.
git_dir=$(git rev-parse --absolute-git-dir)
commit_count=$(git rev-list --all --count)
if [[ "$commit_count" == 0 ]]; then
    printf 'No Git commits available to audit.\n' >&2
    exit 2
fi
printf '\nGit directory: %s; reachable commits: %s\n' "$git_dir" "$commit_count"
run gitleaks git --redact=100 --log-opts=--all . || status=1
snapshot=$(mktemp -d)
trap 'rm -rf -- "$snapshot"' EXIT
# Save the NUL-delimited manifest separately so Git failures propagate.
git ls-files -z --cached --others --exclude-standard > "$snapshot/manifest"
mkdir "$snapshot/files"
count=0
bytes=0
while IFS= read -r -d '' file; do
    if [[ -f "$file" && ! -L "$file" ]]; then
        mkdir -p -- "$snapshot/files/$(dirname -- "$file")"
        cp -- "$file" "$snapshot/files/$file"
        count=$((count + 1))
        size=$(wc -c < "$snapshot/files/$file")
        bytes=$((bytes + size))
    fi
done < "$snapshot/manifest"
printf '\nWorking-tree snapshot: %s files, %s bytes\n' "$count" "$bytes"
if (( count == 0 || bytes == 0 )); then
    printf 'Refusing to scan an empty working-tree snapshot.\n' >&2
    exit 2
fi
run gitleaks dir --redact=100 "$snapshot/files" || status=1
exit "$status"
