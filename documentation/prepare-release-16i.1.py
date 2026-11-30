#!/usr/bin/env python3
"""Prepare Pushover 1.1.0 and consumer docs without staging or publishing."""
import argparse
from pathlib import Path
import re
import tomllib

VERSION = '1.1.0'
OLD = '1.1.0.dev0'


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read(path):
    require(path.is_file() and not path.is_symlink(), f'Expected regular file: {path}')
    return path.read_text(encoding='utf-8')


def once(text, old, new, label):
    if new in text and old not in text:
        return text
    require(text.count(old) == 1, f'Unexpected source layout: {label}')
    return text.replace(old, new, 1)


def block(text, start, end, body):
    require(text.count(start) == text.count(end) == 1 and text.index(start) < text.index(end),
            f'Unexpected README markers: {start}')
    a, b = text.index(start), text.index(end) + len(end)
    return text[:a] + start + '\n' + body + '\n' + end + text[b:]


def probe(text):
    old = "    check(dist.version == '1.1.0.dev0', 'Unexpected development distribution version')"
    new = "    with (args.checkout / 'pyproject.toml').open('rb') as stream:\n        expected_version = tomllib.load(stream)['project']['version']\n    check(dist.version == expected_version, f'Expected distribution {expected_version}, found {dist.version}')"
    text = once(text, old, new, 'integration probe version check')
    if 'import tomllib\n' not in text:
        text = once(text, 'import tempfile\n', 'import tempfile\nimport tomllib\n', 'probe imports')
    compile(text, '<integration probe>', 'exec')
    return text


WHEEL = 'python3 -m pip install /path/to/dgm_pushover-1.1.0-py3-none-any.whl'
FRAME = '''For optional notifications, use the separately maintained [Pushover project](https://github.com/davidgmccall/pushover). Version 1.1.0 supports standard Python installation. Install a verified wheel from the project releases using the frame's Python interpreter, or install a reviewed checkout in editable mode:

```bash
''' + WHEEL + '''
# Alternative for development (use instead of the wheel):
# python3 -m pip install -e /path/to/pushover
export PUSHOVER_CONFIG_FILE="/absolute/private/path/pushover_secrets.py"
```

Set the configuration path in the actual launcher or service environment. Use only a trusted private Python configuration file; keep credentials outside Git. No custom `PYTHONPATH` or legacy `local-pushover.pth` file is needed. Notifications remain optional; backend failures do not terminate the frame, and duplicate suppression does not request process exit by default. Use `--nopushover` to disable notifications entirely. Database exception notifications use the backend default application unless `PUSHOVER_DB_APP_TOKEN` is set in the process environment to a configured application token or alias.'''
HOLIDAY_START = 'Pushover is optional and is not bundled with Holiday Display.'
HOLIDAY_NEW = HOLIDAY_START + ''' Version 1.1.0 of the [Pushover distribution](https://github.com/davidgmccall/pushover) supports standard installation. Install a verified wheel from the project releases with the same Python interpreter as the display, or use a reviewed editable checkout:

```bash
''' + WHEEL + '''
# Alternative for development (use instead of the wheel):
# python3 -m pip install -e /path/to/pushover
export PUSHOVER_CONFIG_FILE="/absolute/private/path/pushover_secrets.py"
```

'''


def frame_readme(text):
    start, end = 'For optional notifications, ', 'For the web interface, install Node.js and npm, then run:'
    require(text.count(start) == text.count(end) == 1 and text.index(start) < text.index(end), 'Unexpected picture-frame README layout')
    a, b = text.index(start), text.index(end)
    old = text[a:b]
    require('pushover' in old.lower() and '--nopushover' in old and not re.search(r'^#{1,6} ', re.sub(r'(?ms)^```[^\n]*\n.*?^```[^\n]*$', '', old), re.M), 'Unexpected picture-frame notification section')
    # Refuse to replace unrelated paragraphs inserted between known sections.
    for paragraph in old.strip().split('\n\n'):
        require(paragraph.startswith((start, '```', 'Set `PUSHOVER_CONFIG_FILE`', 'Set the configuration path', 'Do not copy private', 'Notifications remain optional', 'Keep credentials outside', 'Database exception notifications', 'The configuration', 'Use the', 'Use only')),
                'Unrecognized picture-frame notification paragraph; inspect before editing')
    return text[:a] + FRAME + '\n\n' + text[b:]


def holiday_readme(text):
    end = 'Set `PUSHOVER_APP_TOKEN` privately in the launch environment'
    require(text.count(HOLIDAY_START) == text.count(end) == 1 and text.index(HOLIDAY_START) < text.index(end), 'Apply Holiday Display Phase 16g README update first')
    a, b = text.index(HOLIDAY_START), text.index(end)
    old = text[a:b]
    require('PUSHOVER_CONFIG_FILE' in old and 'pip install' in old and not re.search(r'^#{1,6} ', re.sub(r'(?ms)^```[^\n]*\n.*?^```[^\n]*$', '', old), re.M), 'Unexpected Holiday Display notification section')
    return text[:a] + HOLIDAY_NEW + text[b:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Write changes; default is preview')
    parser.add_argument('--frame', type=Path, default=Path.home() / 'bin/all/picture-frame')
    parser.add_argument('--holiday', type=Path, default=Path.home() / 'bin/pi/holiday_display')
    args = parser.parse_args()
    p = Path(__file__).resolve().parents[1]
    f, h = args.frame.resolve(), args.holiday.resolve()
    for root, marker in [(p, 'pushover.py'), (f, 'picture-frame.py'), (h, 'holiday_display.py')]:
        require((root / marker).is_file() and (root / '.git').exists(), f'Wrong repository: {root}')
    require(len({p, f, h}) == 3, 'Expected separate repositories')
    updates = {}
    path = p / 'pyproject.toml'
    text = read(path)
    project = tomllib.loads(text)['project']
    require(project['name'] == 'dgm-pushover' and project['version'] in (OLD, VERSION), 'Unexpected distribution name/version')
    if project['version'] == OLD:
        text = once(text, f'version = "{OLD}"', f'version = "{VERSION}"', 'pyproject version')
    require(tomllib.loads(text)['project']['version'] == VERSION, 'Version update failed')
    updates[path] = text
    path = p / 'README.md'
    text = read(path)
    require(text.startswith('# Pushover Python Utility\n') and 'PUSHOVER_CONFIG_FILE' in text and 'pip install -e .' in text, 'Apply Phase 16c README update first')
    text = block(text, '<!-- phase-15b.2-verification:start -->', '<!-- phase-15b.2-verification:end -->',
        '![Recorded Python tests](https://img.shields.io/badge/recorded%20Python%20tests-43%20passing-brightgreen)\n'
        '![Recorded Python coverage](https://img.shields.io/badge/recorded%20Python%20coverage-100%25-brightgreen)\n\n'
        'Latest recorded local verification (2026-11-30, Python 3.14.4, development version): **43 Python tests passed**, 263 statements and 74 branches covered (100%). These are recorded results, not live CI status. See the [changelog](documentation/CHANGELOG.md).')
    text = block(text, '<!-- phase-15b.3-release:start -->', '<!-- phase-15b.3-release:end -->',
        '![Package version](https://img.shields.io/badge/package%20version-1.1.0-blue)\n\n**Release version:** `1.1.0` (publication pending). See [release preparation](documentation/RELEASE-16i.1.md).')
    marker = '<!-- phase-16i.1-wheel -->'
    if marker not in text:
        text = once(text, '## Installation\n', '## Installation\n\n' + marker + '\nFor a normal installation, download the verified wheel and its `SHA256SUMS` from the project releases once published, verify the checksum, and install the wheel using your application interpreter:\n\n```bash\n' + WHEEL + '\npython3 -m pushover --help\n```\n\nFor development, use the editable checkout below. The package is not published to PyPI.\n', 'installation heading')
    text = text.replace('It can be placed alongside the source checkout (with editable installation) or elsewhere on the Python module search path.', 'It can be placed on the Python module search path. Editable installation alone does not guarantee discovery of an adjacent private module; prefer the explicit configuration path below.')
    updates[path] = text
    path = p / 'documentation/CHANGELOG.md'
    text = read(path)
    heading = '## 1.1.0 (release preparation)'
    if heading not in text:
        match = re.search(r'^## ', text, re.M)
        require(match is not None and text.startswith('# Pushover'), 'Unexpected changelog layout')
        entry = heading + '\n\n- Add standard Python packaging (`dgm-pushover`), editable installs, wheel and source distributions, and a `pushover` console command.\n- Defer private credential loading until first use; support trusted external Python configuration via `PUSHOVER_CONFIG_FILE` while preserving the existing notification API.\n- Verify both display integrations without the legacy `.pth` file.\n- Add distribution allowlists, checksum verification, offline install/runtime/uninstall probes and packaging CI on Python 3.13 and 3.14.\n- Recorded development verification: 43 Pushover tests and 1,304 combined tests with full measured coverage; automated source, history, dependency and distribution scans passed. Final release builds and hosted pipelines are pending.\n\n'
        text = text[:match.start()] + entry + text[match.start():]
    updates[path] = text
    updates[f / 'README.md'] = frame_readme(read(f / 'README.md'))
    updates[h / 'README.md'] = holiday_readme(read(h / 'README.md'))
    for root, name in [(f, 'verify-pushover-16f.py'), (h, 'verify-pushover-16g.py')]:
        path = root / 'documentation' / name
        updates[path] = probe(read(path))
    # All input validation precedes writes. Preserve file modes; no Git mutations.
    for path, text in updates.items():
        if read(path) == text:
            print(f'UNCHANGED: {path}')
        else:
            print(f'{"UPDATE" if args.apply else "WOULD UPDATE"}: {path}')
            if args.apply:
                path.write_text(text, encoding='utf-8')
    print('PASS: release preparation' if args.apply else 'PASS: preview; rerun with --apply to write')


if __name__ == '__main__':
    main()
