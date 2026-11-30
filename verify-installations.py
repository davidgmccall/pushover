#!/usr/bin/env python3
"""Verify previously audited Pushover archives without using live credentials."""
import argparse
import hashlib
import os
import re
import shutil
# Explicit interpreter paths and argument vectors are used below.
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path


GUARD = '''import socket

def blocked(*args, **kwargs):
    raise AssertionError("Network access blocked by installation verifier")

socket.socket.connect = blocked
socket.socket.connect_ex = blocked
socket.create_connection = blocked
socket.getaddrinfo = blocked
socket.gethostbyname = blocked
socket.gethostbyname_ex = blocked
'''

PROBE = '''import contextlib
import datetime
import http.client
import importlib.metadata as metadata
import importlib.util
import io
import json
import os
from pathlib import Path
import site
import socket
import sys
from unittest.mock import patch
from urllib.parse import parse_qs

assert not site.ENABLE_USER_SITE
assert sys.prefix != sys.base_prefix
assert socket.create_connection.__module__ == '_pushover_install_guard'
try:
    socket.create_connection(('localhost', 1))
except AssertionError as error:
    assert 'Network access blocked' in str(error)
else:
    raise AssertionError('Network guard failed')
assert importlib.util.find_spec('pushover_secrets') is None
import pushover
assert 'pushover_secrets' not in sys.modules
assert not pushover._credentials_loaded
assert Path(pushover.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
assert metadata.version('dgm-pushover') == sys.argv[1]
assert not metadata.requires('dgm-pushover')
assert not any(Path(p).name == 'local-pushover.pth' for d in site.getsitepackages() for p in Path(d).glob('*.pth'))
print('PASS: isolated import, metadata and no legacy configuration')

home = Path.home()
config = home / 'private-config.py'
config.write_text("APP_TOKENS = {'offline-app': 'offline'}\\nNAME_TOKENS = {'offline': 'offline-app'}\\nUSER_KEY = 'offline-recipient'\\n")
config.chmod(0o600)
os.environ['PUSHOVER_CONFIG_FILE'] = str(config)

class FrozenTime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 1, 15, 12, 0, 0, tzinfo=tz)

requests = []
class Response:
    status = 200
    def read(self):
        return b'{"status": 1}'
    def close(self):
        pass

class Connection:
    def __init__(self, host, timeout):
        assert host == 'api.pushover.net:443'
        assert timeout == pushover.NETWORK_TIMEOUT
    def request(self, method, path, body, headers):
        assert method == 'POST' and path == '/1/messages.json'
        requests.append(parse_qs(body))
    def getresponse(self):
        return Response()
    def close(self):
        pass

with patch.object(http.client, 'HTTPSConnection', Connection), patch.object(pushover, 'datetime', FrozenTime), contextlib.redirect_stdout(io.StringIO()):
    for _ in range(12):
        pushover.pushMessage('offline verification', 'offline', title='installation test', exit_too_many_duplicates=False)
    assert len(requests) == 1
    assert requests[0] == {'token': ['offline-app'], 'user': ['offline-recipient'], 'title': ['installation test'], 'message': ['offline verification']}
    pushover.pushMessage('second message', 'offline', title='installation test', exit_too_many_duplicates=False)
    assert len(requests) == 2
state = list((Path(os.environ['XDG_STATE_HOME']) / 'pushover').glob('*.json'))
assert len(state) == 1
assert json.loads(state[0].read_text())['month01'] == 2
print('PASS: external synthetic credentials, simulated requests and duplicate suppression')
'''


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args, *, env, cwd, expected=0, contains=None):
    print('\n\033[7m ' + ' '.join(map(str, args)) + ' \033[0m', flush=True)
    # The caller supplies fixed executable paths; no shell is involved.
    result = subprocess.run(args, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False, timeout=300)  # nosec B603
    print(result.stdout, end='', flush=True)
    require(result.returncode == expected, f'Expected exit {expected}, got {result.returncode}')
    if contains is not None:
        require(contains in result.stdout, 'Expected output not found')
    return result.stdout


def snapshot(directory, target):
    """Copy exactly the two verified archives; do not use arbitrary manifest paths."""
    lines = (directory / 'SHA256SUMS').read_text().splitlines()
    files = {}
    for line in lines:
        match = re.fullmatch(r'([0-9a-f]{64})  (dgm_pushover-(\d+\.\d+\.\d+(?:\.dev\d+)?)(\.tar\.gz|-py3-none-any\.whl))', line)
        require(match is not None, 'Unexpected checksum entry')
        digest, name, version, suffix = match.groups()
        require(suffix not in files, 'Duplicate artifact')
        source = directory / name
        require(source.is_file() and not source.is_symlink(), f'Invalid artifact: {name}')
        destination = target / name
        shutil.copyfile(source, destination)
        require(hashlib.sha256(destination.read_bytes()).hexdigest() == digest, f'Checksum mismatch: {name}')
        files[suffix] = (destination, version)
    require(set(files) == {'.tar.gz', '-py3-none-any.whl'}, 'Both distribution formats required')
    require(len({item[1] for item in files.values()}) == 1, 'Artifact versions differ')
    print('PASS: both artifact checksums', flush=True)
    return files


def verify(artifact, version, kind, wheelhouse, root):
    work = root / kind
    work.mkdir()
    home = work / 'home'
    home.mkdir()
    env = {
        'HOME': str(home), 'PATH': os.defpath, 'LANG': 'C.UTF-8',
        'XDG_CONFIG_HOME': str(home / 'config'), 'XDG_STATE_HOME': str(home / 'state'),
        'XDG_CACHE_HOME': str(home / 'cache'), 'PIP_CONFIG_FILE': os.devnull,
        'PIP_DISABLE_PIP_VERSION_CHECK': '1', 'PIP_NO_INPUT': '1',
        'PUSHOVER_STORAGE': 'local', 'PUSHOVER_CONFIG_FILE': str(home / 'missing.py'),
    }
    venv = work / 'venv'
    run([sys.executable, '-I', '-m', 'venv', str(venv)], env=env, cwd=work)
    python = str(venv / 'bin/python')
    pip = [python, '-I', '-m', 'pip']
    # Fresh venvs can inherit an older pip from ensurepip. Upgrade offline
    # from the audited wheelhouse before installing either distribution.
    run(pip + ['install', '--no-index', '--no-deps', '--no-cache-dir',
               '--find-links', str(wheelhouse), '--upgrade', 'pip>=26.2'],
        env=env, cwd=work)
    install = pip + ['install', '--no-index', '--no-deps', '--no-cache-dir']
    if kind == 'source':
        install += ['--find-links', str(wheelhouse)]
    run(install + [str(artifact)], env=env, cwd=work)
    site = Path(run([python, '-I', '-c', 'import sysconfig; print(sysconfig.get_path("purelib"))'],
                    env=env, cwd=work).strip())
    require(site.is_relative_to(venv), 'Unexpected site-packages location')
    guard = site / '_pushover_install_guard.py'
    require(not guard.exists(), 'Unexpected existing guard module')
    guard.write_text(GUARD)
    (site / 'pushover-install-guard.pth').write_text('import _pushover_install_guard\n')
    run([python, '-I', '-c', 'import socket; assert socket.create_connection.__module__ == "_pushover_install_guard"'], env=env, cwd=work)
    run([python, '-I', '-m', 'pushover', '--help'], env=env, cwd=work, contains='usage:')
    console = str(venv / 'bin/pushover')
    run([console, '--help'], env=env, cwd=work, contains='usage:')
    run([python, '-I', '-m', 'pushover', 'offline missing config'], env=env, cwd=work,
        expected=213, contains='Unable to load Pushover credentials')
    # Check that no actual socket connection can be attempted during the probe.
    probe = work / 'probe.py'
    probe.write_text(PROBE)
    run([python, '-I', str(probe), version], env=env, cwd=work)
    run(pip + ['check'], env=env, cwd=work)
    run(pip + ['uninstall', '-y', 'dgm-pushover'], env=env, cwd=work)
    run([python, '-I', '-c', 'import importlib.util; assert importlib.util.find_spec("pushover") is None'], env=env, cwd=work)
    require(not Path(console).exists(), 'Console executable survived uninstall')
    print(f'PASS: {kind} installation, runtime and uninstall', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifacts', type=Path, help='Audited distribution directory')
    parser.add_argument('--wheelhouse', required=True, type=Path, help='Local audited pip and setuptools wheel directory')
    args = parser.parse_args()
    require(sys.platform.startswith('linux') and sys.version_info >= (3, 13), 'Linux and Python 3.13+ required')
    wheelhouse = args.wheelhouse.resolve(strict=True)
    require(wheelhouse.is_dir(), 'Expected wheelhouse directory')
    with tempfile.TemporaryDirectory(prefix='pushover-install-') as directory:
        root = Path(directory)
        artifacts = root / 'artifacts'
        artifacts.mkdir()
        files = snapshot(args.artifacts.resolve(strict=True), artifacts)
        for suffix, kind in [('-py3-none-any.whl', 'wheel'), ('.tar.gz', 'source')]:
            artifact, version = files[suffix]
            verify(artifact, version, kind, wheelhouse, root)
    print('\nPASS: both isolated installations verified and temporary environments removed.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f'FAIL: {error}')
