#!/usr/bin/env bash
# Build and verify distributions in the same way on both CI platforms.
set -euo pipefail
umask 077
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
python="$(command -v python3)"
# Derive a stable timestamp before entering the isolated build environment.
SOURCE_DATE_EPOCH="$(git -C "$root" log -1 --format=%ct)"
[[ "$SOURCE_DATE_EPOCH" =~ ^[0-9]+$ ]] || { echo "Missing commit timestamp" >&2; exit 1; }
export SOURCE_DATE_EPOCH TZ=UTC LC_ALL=C
printf 'SOURCE_DATE_EPOCH=%s\n' "$SOURCE_DATE_EPOCH"
run() { printf '\n\033[7m %s \033[0m\n' "$*"; "$@"; }
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || fail 'Linux x86_64 runner required'
for tool in curl tar sha256sum; do command -v "$tool" >/dev/null || fail "Missing tool: $tool"; done
"$python" -I -c 'import sys; sys.exit(0 if sys.version_info[:2] in ((3, 13), (3, 14)) else "Python 3.13 or 3.14 required")'
work="$(mktemp -d "${TMPDIR:-/tmp}/pushover-packaging-ci.XXXXXXXX")"
output=''
published=0
cleanup() {
    if [[ "$published" == 0 && -n "$output" ]]; then rm -rf -- "$output"; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
# No personal HOME, pip configuration or credential file is used for packaging.
export HOME="$work/home" XDG_CONFIG_HOME="$work/home/config" XDG_CACHE_HOME="$work/home/cache" XDG_STATE_HOME="$work/home/state"
while IFS= read -r var; do unset "$var"; done < <(compgen -e | grep -E '^(PIP_|PUSHOVER_)' || true)
export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_INPUT=1
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV
mkdir -p "$HOME/.local/bin" "$work/source" "$work/wheelhouse"
# Pinned official Linux x64 release asset digest, from the upstream release.
gitleaks_version=8.30.1
gitleaks_sha=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
archive="$work/gitleaks.tar.gz"
run curl --fail --silent --show-error --location --retry 3 --connect-timeout 30 --max-time 180 \
    --output "$archive" "https://github.com/gitleaks/gitleaks/releases/download/v${gitleaks_version}/gitleaks_${gitleaks_version}_linux_x64.tar.gz"
printf '%s  %s\n' "$gitleaks_sha" "$archive" | sha256sum -c -
run tar -xzf "$archive" -C "$HOME/.local/bin" gitleaks
[[ -f "$HOME/.local/bin/gitleaks" && ! -L "$HOME/.local/bin/gitleaks" ]] || fail 'Invalid scanner executable'
[[ "$("$HOME/.local/bin/gitleaks" version)" == "$gitleaks_version" ]] || fail 'Unexpected scanner version'
# A disposable build environment and wheelhouse; pins match the locally audited toolchain.
run "$python" -I -m venv "$work/venv"
build_python="$work/venv/bin/python"
run "$build_python" -I -m pip download --index-url https://pypi.org/simple \
    --only-binary=:all: --no-deps --dest "$work/wheelhouse" 'pip==26.3' 'setuptools==84.2.1'
run "$build_python" -I -m pip install --no-index --no-deps --find-links "$work/wheelhouse" \
    --upgrade 'pip==26.3' 'setuptools==84.2.1'
run "$build_python" -I -m pip check
run "$build_python" -I -c 'from importlib.metadata import version; import sys; sys.exit(0 if (version("pip"), version("setuptools")) == ("26.3", "84.2.1") else "Unexpected build toolchain")'
# Work on a fresh copy, so ignored files and previous builds cannot enter CI artifacts.
for file in pushover.py pyproject.toml MANIFEST.in README.md LICENSE pushover_secrets.py.example build-distributions.py verify-installations.py normalize_sdist.py; do
    [[ -f "$root/$file" && ! -L "$root/$file" ]] || fail "Missing or unsafe input: $file"
    cp -- "$root/$file" "$work/source/$file"
done
run "$build_python" -I "$work/source/build-distributions.py"
shopt -s nullglob
builds=("$work/source/dist/"audited-*)
[[ "${#builds[@]}" == 1 && -d "${builds[0]}" ]] || fail 'Expected exactly one audited build'
(cd -- "${builds[0]}"; run sha256sum -c SHA256SUMS)
run "$build_python" -I "$work/source/verify-installations.py" "${builds[0]}" --wheelhouse "$work/wheelhouse"
# Only verified distributions and checksums are exposed to the artifact uploader.
[[ ! -L "$root/dist" ]] || fail 'Refusing symlinked dist directory'
mkdir -p "$root/dist"
output="$(mktemp -d "$root/dist/ci-packaging-XXXXXXXX")"
cp -- "${builds[0]}"/* "$output/"
(cd -- "$output"; run sha256sum -c SHA256SUMS)
published=1
printf '\nPASS: packaging CI build, distribution scans and isolated installations\n'
printf 'Verified artifacts: %s\n' "$output"
