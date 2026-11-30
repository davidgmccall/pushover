#!/usr/bin/env python3
"""Preview, selectively stage, and audit the Phase 16 release candidate."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import subprocess  # nosec B404 - fixed executables and argument lists, no shell
import tarfile
import tempfile
import zipfile

PUSH = {
    '.github/workflows/tests.yml', '.gitlab-ci.yml', 'README.md',
    'documentation/CHANGELOG.md', 'pushover.py', 'tests/test_pushover.py',
    'MANIFEST.in', 'build-distributions.py', 'pyproject.toml', 'packaging_ci.bash',
    'verify-installations.py', 'verify-projects-phase16h.1.bash',
    'verify-security-phase16h.2.bash', 'documentation/PACKAGING-AUDIT-16a.md',
    'documentation/RELEASE-16i.1.md', 'documentation/prepare-release-16i.1.py',
    'documentation/RELEASE-16i.3a.md', 'documentation/stage-release-16i.3a.py',
} | {f'documentation/PACKAGING-{phase}.md' for phase in
     ('16b', '16c', '16d', '16e', '16h.1', '16h.2', '16h.2b', '16h.3')}
FRAME = {'README.md', 'documentation/PACKAGING-16f.md',
         'documentation/PACKAGING-16h.2b.md', 'documentation/verify-pushover-16f.py'}
HOLIDAY = {'README.md', 'documentation/PACKAGING-16g.md',
           'documentation/update-readme-16g.py', 'documentation/verify-pushover-16g.py'}
OBSOLETE = {'documentation/README-16c.patch'}
INPUTS = {'README.md', 'LICENSE', 'MANIFEST.in', 'pyproject.toml',
          'pushover.py', 'pushover_secrets.py.example'}
DIGESTS = {
    'dgm_pushover-1.1.0.tar.gz': 'cf3a3744e49f002a500ae90a0058d5164dd82a8b2eec5433d97ad67bce81e5d7',
    'dgm_pushover-1.1.0-py3-none-any.whl': '491ba0a3d58e5ead53059969b3554474caab3d3c3cd1098019c4441b90978701',
}


def require(condition, message):
    if not condition:
        raise SystemExit(f'ERROR: {message}')


def run(args, *, cwd, stdout=None):
    return subprocess.run(args, cwd=cwd, stdout=stdout, check=True).stdout  # nosec B603 - fixed programs, no shell


def git(repo, *args):
    return run(['git', *args], cwd=repo, stdout=subprocess.PIPE)


def paths(repo, *args):
    return {os.fsdecode(p) for p in git(repo, *args).split(b'\0') if p}


def check_repo(repo, allowed, obsolete, staged=False):
    require(Path(os.fsdecode(git(repo, 'rev-parse', '--show-toplevel')).strip()).resolve() == repo,
            f'Not the expected repository: {repo}')
    index = paths(repo, 'diff', '--cached', '--name-only', '--no-renames', '-z')
    dirty = paths(repo, 'diff', '--name-only', '--no-renames', '-z')
    new = paths(repo, 'ls-files', '--others', '--exclude-standard', '-z')
    require(not (index - allowed), f'Unexpected staged files in {repo}: {sorted(index - allowed)}')
    require(not (dirty - allowed), f'Unexpected modified files in {repo}: {sorted(dirty - allowed)}')
    require(not (new - allowed - obsolete), f'Unexpected untracked files in {repo}: {sorted(new - allowed - obsolete)}')
    require(not (index & dirty), f'Staged files have additional unstaged edits in {repo}')
    require(not paths(repo, 'ls-files', '-u', '-z'), f'Unmerged files in {repo}')
    tracked = paths(repo, 'ls-files', '-z')
    require(not (tracked & obsolete), f'Obsolete patch unexpectedly tracked in {repo}')
    for name in sorted(allowed):
        p = repo / name
        require(p.is_file() and p.resolve() == p and stat.S_ISREG(p.lstat().st_mode),
                f'Missing, linked or non-regular expected file: {p}')
        require(name in tracked or name in new, f'Expected file ignored: {p}')
    changes = index | dirty | (new & allowed)
    if staged:
        require(not dirty and not (new & allowed), f'Expected changes not fully staged in {repo}')
    git(repo, 'diff', '--check')
    git(repo, 'diff', '--cached', '--check')
    print(f'\n\033[7m REPOSITORY: {repo} \033[0m', flush=True)
    for name in sorted(changes):
        print(f'{"STAGED" if name in index else "APPROVED"}: {name}')
    for name in sorted(new & obsolete):
        print(f'EXCLUDED (obsolete, retained locally): {name}')
    return changes


def verify_artifacts(repo, artifacts, staged):
    for name, digest in DIGESTS.items():
        p = artifacts / name
        require(p.is_file() and not p.is_symlink(), f'Missing or linked artifact: {p}')
        require(hashlib.sha256(p.read_bytes()).hexdigest() == digest, f'Artifact digest differs from tested release: {name}')
    manifest = artifacts / 'SHA256SUMS'
    require(manifest.is_file() and not manifest.is_symlink(), 'Missing or linked SHA256SUMS')
    require(sorted(manifest.read_text().splitlines()) == sorted(f'{v}  {k}' for k, v in DIGESTS.items()),
            'Unexpected checksum manifest')
    def contents(name):
        return git(repo, 'show', f':{name}') if staged else (repo / name).read_bytes()
    with tarfile.open(artifacts / 'dgm_pushover-1.1.0.tar.gz', 'r:gz') as source:
        for name in sorted(INPUTS):
            member = source.getmember(f'dgm_pushover-1.1.0/{name}')
            require(member.isfile(), f'Non-regular source archive member: {name}')
            stream = source.extractfile(member)
            require(stream is not None and stream.read() == contents(name), f'Source archive differs: {name}')
    with zipfile.ZipFile(artifacts / 'dgm_pushover-1.1.0-py3-none-any.whl') as wheel:
        for archived, name in [('pushover.py', 'pushover.py'), ('dgm_pushover-1.1.0.dist-info/licenses/LICENSE', 'LICENSE')]:
            require(wheel.read(archived) == contents(name), f'Wheel differs: {name}')
    print(f'PASS: tested release checksums and {"staged" if staged else "working-tree"} packaging inputs match', flush=True)


def scan_index(repo, target, work, scanner, bandit):
    target.mkdir()
    # Read blobs directly, without checkout filters or export-ignore rules.
    for entry in git(repo, 'ls-files', '--stage', '-z').split(b'\0'):
        if not entry:
            continue
        meta, raw = entry.split(b'\t', 1)
        mode, oid, stage = meta.decode('ascii').split()
        name = Path(os.fsdecode(raw))
        require(mode in {'100644', '100755'} and stage == '0' and not name.is_absolute()
                and '..' not in name.parts, f'Unexpected index entry: {name}')
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('wb') as stream:
            run(['git', 'cat-file', 'blob', oid], cwd=repo, stdout=stream)
    empty = work / 'empty-ignore'
    empty.touch()
    run([str(scanner), 'dir', '--redact=100', '--no-banner', '--gitleaks-ignore-path', str(empty), str(target)], cwd=work)
    excludes = ','.join(str(target / p) for p in ('tests', 'benchmarks', 'htmlcov', 'webserver/node_modules'))
    run([str(bandit), '-r', str(target), '-x', excludes], cwd=work)
    print(f'PASS: staged tree security checks: {repo}', flush=True)
    print('Verified staged tree:', git(repo, 'write-tree').decode().strip(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', action='store_true', help='Stage only reviewed files, then audit the complete index')
    args = parser.parse_args()
    home = Path.home()
    repos = [(Path(os.environ.get('PUSHOVER_REPO', home / 'bin/all/pushover')).resolve(), PUSH, OBSOLETE),
             (Path(os.environ.get('FRAME_REPO', home / 'bin/all/picture-frame')).resolve(), FRAME, set()),
             (Path(os.environ.get('HOLIDAY_REPO', home / 'bin/pi/holiday_display')).resolve(), HOLIDAY, set())]
    artifacts = repos[0][0] / 'dist/ci-packaging-2oi3Rhzb'
    scanner = Path(os.environ.get('GITLEAKS', home / '.local/bin/gitleaks')).resolve()
    bandit = Path(os.environ.get('AUDIT', home / '.cache/picture-frame-audit/bin')).resolve() / 'bandit'
    os.environ.update(GIT_PAGER='cat', PAGER='cat')
    os.umask(0o077)
    require(len({repo for repo, _, _ in repos}) == 3, 'Expected three distinct repositories')
    changes = [check_repo(repo, allowed, obsolete) for repo, allowed, obsolete in repos]
    verify_artifacts(repos[0][0], artifacts, False)
    if not args.stage:
        print('PASS: preview only; review paths before running with --stage')
        return
    require(os.access(scanner, os.X_OK) and os.access(bandit, os.X_OK), 'Security scanners unavailable')
    for (repo, _, _), selected in zip(repos, changes):
        if selected:
            git(repo, 'add', '--', *sorted(selected))
    for repo, allowed, obsolete in repos:
        check_repo(repo, allowed, obsolete, staged=True)
    verify_artifacts(repos[0][0], artifacts, True)
    with tempfile.TemporaryDirectory(prefix='pushover-stage-16i-') as temporary:
        work = Path(temporary)
        for number, (repo, _, _) in enumerate(repos):
            scan_index(repo, work / str(number), work, scanner, bandit)
    print('\nPASS: selective staging, release artifact matching and staged security scans')
    print('No commits, tags or pushes performed. Review staged diffs before committing.')


if __name__ == '__main__':
    main()
