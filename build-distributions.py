#!/usr/bin/env python3
"""Build and audit Pushover distributions using a dedicated build interpreter."""
import hashlib
import os
import re
import shutil
# Required to invoke the isolated build interpreter and Gitleaks.
import subprocess  # nosec B404
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

INPUTS = {'pushover.py', 'pyproject.toml', 'MANIFEST.in', 'README.md',
          'LICENSE', 'pushover_secrets.py.example'}
ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args, cwd):
    print('\n\033[7m ' + ' '.join(map(str, args)) + ' \033[0m', flush=True)
    # Internal callers supply executable paths and argument vectors, without a shell.
    subprocess.run(args, cwd=cwd, check=True)  # nosec B603


def build(source, destination, hook):
    destination.mkdir()
    run(sys.executable, '-I', '-c',
        'import sys; from setuptools import build_meta; '
        'print(getattr(build_meta, sys.argv[1])(sys.argv[2]))',
        hook, str(destination), cwd=source)


def unpack_sdist(path, stem, target, expected):
    allowed = INPUTS | {'PKG-INFO', 'setup.cfg', 'dgm_pushover.egg-info/SOURCES.txt'}
    directories = {stem, stem + '/dgm_pushover.egg-info'}
    files = {}
    seen = set()
    with tarfile.open(path, 'r:gz') as archive:
        for member in archive:
            name = member.name
            require(name not in seen, f'Duplicate source archive member: {name}')
            seen.add(name)
            if member.isdir():
                require(name in directories, f'Unexpected source directory: {name}')
                continue
            require(member.isfile() and name.startswith(stem + '/'),
                    f'Unexpected source archive member: {name}')
            relative = name[len(stem) + 1:]
            require(relative in allowed, f'Unexpected source file: {relative}')
            with archive.extractfile(member) as stream:
                files[relative] = stream.read()
    require(set(files) == allowed, 'Source distribution file list mismatch')
    for name in INPUTS:
        require(files[name] == expected[name], f'Source payload changed: {name}')
    for name, data in files.items():
        output = target / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
    return files


def unpack_wheel(path, stem, target, expected, version):
    info = stem + '.dist-info/'
    allowed = {'pushover.py'} | {info + name for name in (
        'licenses/LICENSE', 'METADATA', 'WHEEL', 'entry_points.txt',
        'top_level.txt', 'RECORD')}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) and set(names) == allowed,
                'Wheel file list mismatch: ' + repr(names))
        files = {name: archive.read(name) for name in names}
    require(files['pushover.py'] == expected['pushover.py'], 'Wheel module changed')
    require(files[info + 'licenses/LICENSE'] == expected['LICENSE'], 'Wheel license changed')
    metadata = BytesParser().parsebytes(files[info + 'METADATA'])
    require(metadata['Name'] == 'dgm-pushover' and metadata['Version'] == version,
            'Wheel name/version mismatch')
    require(metadata['Requires-Python'] == '>=3.13' and not metadata.get_all('Requires-Dist'),
            'Unexpected Python requirement or runtime dependency')
    require(metadata['License-Expression'] == 'MIT', 'Unexpected license metadata')
    require(files[info + 'entry_points.txt'].decode().strip() ==
            '[console_scripts]\npushover = pushover:main', 'Unexpected entry point')
    for name, data in files.items():
        output = target / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
    return files


def main():
    from importlib.metadata import version as installed_version
    print('Build interpreter:', sys.executable, flush=True)
    print('Setuptools:', installed_version('setuptools'), flush=True)
    scanner = Path.home() / '.local/bin/gitleaks'
    require(scanner.is_file() and os.access(scanner, os.X_OK),
            f'Gitleaks executable required: {scanner}')
    expected = {}
    for name in sorted(INPUTS):
        path = ROOT / name
        require(path.is_file() and not path.is_symlink(), f'Missing or unsafe input: {name}')
        expected[name] = path.read_bytes()
    project = tomllib.loads(expected['pyproject.toml'].decode())['project']
    version = project['version']
    require(project['name'] == 'dgm-pushover' and re.fullmatch(r'\d+\.\d+\.\d+(?:\.dev\d+)?', version),
            'Unexpected package identity or version')
    require(b'Permission is hereby granted' in expected['LICENSE'] and
            b'THE SOFTWARE IS PROVIDED "AS IS"' in expected['LICENSE'],
            'Expected full MIT license, not a placeholder')
    stem = 'dgm_pushover-' + version
    with tempfile.TemporaryDirectory(prefix='pushover-build-') as work:
        work = Path(work)
        source = work / 'source'
        source.mkdir()
        for name, data in expected.items():
            (source / name).write_bytes(data)
        # No repository-specific ignore file is copied into any scan directory.
        def scan(directory):
            run(str(scanner), 'dir', '--redact=100', '--no-banner', str(directory), cwd=work)
        scan(source)
        sdist_dir, wheel_dir, rebuilt_dir = (work / n for n in ('sdist', 'wheel', 'rebuilt'))
        build(source, sdist_dir, 'build_sdist')
        sdist = sdist_dir / (stem + '.tar.gz')
        if 'SOURCE_DATE_EPOCH' in os.environ:
            run(sys.executable, '-I', str(ROOT / 'normalize_sdist.py'), str(sdist), cwd=work)
        rebuilt_source = work / 'unpacked-source'
        unpack_sdist(sdist, stem, rebuilt_source, expected)
        scan(rebuilt_source)
        build(source, wheel_dir, 'build_wheel')
        wheel = wheel_dir / (stem + '-py3-none-any.whl')
        wheel_files = unpack_wheel(wheel, stem, work / 'unpacked-wheel', expected, version)
        scan(work / 'unpacked-wheel')
        build(rebuilt_source, rebuilt_dir, 'build_wheel')
        rebuilt = rebuilt_dir / wheel.name
        rebuilt_files = unpack_wheel(rebuilt, stem, work / 'unpacked-rebuilt', expected, version)
        scan(work / 'unpacked-rebuilt')
        require(wheel_files == rebuilt_files, 'Rebuilt wheel member contents differ')
        dist = ROOT / 'dist'
        require(not dist.is_symlink(), 'Refusing symlinked dist directory')
        dist.mkdir(exist_ok=True)
        output = Path(tempfile.mkdtemp(prefix=f'audited-{version}-', dir=dist))
        try:
            checksums = []
            for artifact in (sdist, wheel):
                shutil.copyfile(artifact, output / artifact.name)
                checksums.append(f'{hashlib.sha256(artifact.read_bytes()).hexdigest()}  {artifact.name}')
            (output / 'SHA256SUMS').write_text('\n'.join(checksums) + '\n')
        except BaseException:
            shutil.rmtree(output)
            raise
        print('\nPASS: distribution allowlists, metadata, rebuild and credential scans', flush=True)
        print('Audited artifacts:', output)
        print('\n'.join(checksums))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f'FAIL: {error}')
