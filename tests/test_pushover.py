import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch, Mock

class PushoverTests(unittest.TestCase):
    def setUp(self):
        # Fail closed even if an import or runpy replaces the HTTP module.
        import socket
        for name in ('connect', 'connect_ex', 'sendto'):
            guard = patch.object(socket.socket, name, side_effect=AssertionError('Live network forbidden in tests'))
            guard.start()
            self.addCleanup(guard.stop)
        dns_guard = patch.object(socket, 'getaddrinfo', side_effect=AssertionError('Live DNS forbidden in tests'))
        dns_guard.start()
        self.addCleanup(dns_guard.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        secrets = types.ModuleType('pushover_secrets')
        secrets.NAME_TOKENS = {'framepi': 'fake-frame', 'dropbox': 'fake-dropbox'}
        secrets.APP_TOKENS = {v:k for k,v in secrets.NAME_TOKENS.items()}
        secrets.USER_KEY = 'fake-user'
        spec = importlib.util.spec_from_file_location('pushover_under_test', Path(__file__).resolve().parents[1] / 'pushover.py')
        self.mod = importlib.util.module_from_spec(spec)
        guard = patch.dict(sys.modules, {'pushover_secrets': secrets})
        guard.start()
        self.addCleanup(guard.stop)
        spec.loader.exec_module(self.mod)
        self.real_logger = self.mod.PushOverUnbufferedLogger
        for target, kwargs in [(patch.dict(os.environ, {}, clear=True), {}), (patch.object(self.mod.Path, 'home', return_value=self.home), {}), (patch.object(self.mod, 'PushOverUnbufferedLogger'), {}), (patch.object(self.mod.http.client, 'HTTPSConnection'), {})]:
            result = target.start(); self.addCleanup(target.stop)
            if isinstance(result, Mock):
                if not hasattr(self, 'logger'): self.logger = result
                else: self.network = result
        self.mod._load_credentials()
        self.network.return_value.getresponse.return_value.status = 200
        self.network.return_value.getresponse.return_value.read.return_value = b'{"status": 1}'
    def test_local_default(self):
        self.assertEqual(self.mod.metadata_directory(), self.home / '.local/state/pushover')
        self.mod.pushMessage('hello')
        self.mod.pushMessage('hello')
        self.network.return_value.request.assert_called_once()
        data = json.loads(next(self.mod.metadata_directory().glob('*.json')).read_text())
        self.assertEqual(data['duplicate_message'], 1)
    def test_legacy(self):
        legacy = self.home / 'Dropbox/Environment/hosts'
        legacy.mkdir(parents=True)
        self.assertEqual(self.mod.metadata_directory(), legacy)
        os.environ['PUSHOVER_STORAGE'] = 'local'
        self.assertNotEqual(self.mod.metadata_directory(), legacy)
    def test_shared(self):
        os.environ.update(PUSHOVER_STORAGE='shared', PUSHOVER_METADATA_DIR=str(self.home / 'shared'))
        self.mod.pushMessage('hello', app_token='dropbox')
        self.assertTrue((self.home / 'shared' / (self.mod.state_stem('fake-dropbox', 'dropbox') + '.json')).exists())
    def test_disabled(self):
        os.environ['PUSHOVER_STORAGE'] = 'disabled'
        self.mod.pushMessage('hello'); self.mod.pushMessage('hello')
        self.assertEqual(self.network.return_value.request.call_count, 2)
        self.assertFalse(list(self.home.rglob('*.json')))
    def test_xdg(self):
        os.environ['XDG_STATE_HOME'] = str(self.home / 'state')
        self.assertEqual(self.mod.metadata_directory(), self.home / 'state/pushover')
    def test_invalid_mode(self):
        os.environ['PUSHOVER_STORAGE'] = 'bad'
        with self.assertRaises(ValueError): self.mod.metadata_directory()
    def test_missing_shared_path(self):
        os.environ['PUSHOVER_STORAGE'] = 'shared'
        with self.assertRaises(KeyError): self.mod.metadata_directory()
    def test_corrupt_metadata(self):
        directory = self.mod.metadata_directory(); directory.mkdir(parents=True)
        (directory / 'push_over_fake-frame_framepi.json').write_text('{')
        with self.assertRaises(SystemExit) as error: self.mod.pushMessage('hello')
        self.assertEqual(error.exception.code, 123)
        self.network.assert_not_called()
    def test_hour_limit(self):
        for i in range(14): self.mod.pushMessage(str(i))
        self.assertEqual(self.network.return_value.request.call_count, 13)
    def test_truncation(self):
        from urllib.parse import parse_qs
        self.mod.pushMessage('x'*2000, title='y'*500)
        body = parse_qs(self.network.return_value.request.call_args.args[2])
        self.assertLessEqual(len(body['message'][0]), 1024)
        self.assertLessEqual(len(body['title'][0]), 246)

    def seed(self, **changes):
        now = self.mod.datetime.now()
        data = {f'month{now.month:02d}': 1, f'hour{now.hour:02d}': 1,
                'last_message': 'old', 'duplicate_message': 0,
                'over_hour': 0, 'over_month': 0}
        data.update(changes)
        directory = self.mod.metadata_directory()
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / (self.mod.state_stem('fake-frame', 'framepi') + '.json')
        path.write_text(json.dumps(data))
        return path

    def test_month_limit(self):
        path = self.seed(**{f'month{self.mod.datetime.now().month:02d}': 10000})
        self.mod.pushMessage('new')
        self.network.assert_not_called()
        self.assertEqual(json.loads(path.read_text())['over_month'], 1)

    def test_duplicate_exit(self):
        path = self.seed(duplicate_message=9)
        with self.assertRaises(SystemExit) as error:
            self.mod.pushMessage('old')
        self.assertEqual(error.exception.code, 255)
        self.assertEqual(json.loads(path.read_text())["duplicate_message"], 10)
        self.network.assert_not_called()

    def test_duplicate_no_exit(self):
        path = self.seed(duplicate_message=9)
        self.mod.pushMessage('old', exit_too_many_duplicates=False)
        self.assertEqual(json.loads(path.read_text())['duplicate_message'], 10)
        self.network.assert_not_called()

    def test_hour_rollover(self):
        now = self.mod.datetime.now()
        path = self.seed()
        data = json.loads(path.read_text())
        del data[f'hour{now.hour:02d}']
        previous = f'hour{(now.hour-1)%24:02d}'
        data[previous] = 13
        path.write_text(json.dumps(data))
        self.mod.pushMessage('old')
        data = json.loads(path.read_text())
        self.assertNotIn(previous, data)
        self.assertEqual(data[f'hour{now.hour:02d}'], 1)
        self.network.return_value.request.assert_called_once()

    def test_month_rollover(self):
        path = self.seed()
        path.write_text('{}')
        self.mod.pushMessage('new')
        self.assertEqual(json.loads(path.read_text())[f'month{self.mod.datetime.now().month:02d}'], 1)

    def test_unknown_token(self):
        with self.assertRaises(SystemExit) as error:
            self.mod.pushMessage('hello', app_token='unknown')
        self.assertEqual(error.exception.code, 213)
        self.network.assert_not_called()

    def test_network_failure(self):
        self.network.return_value.request.side_effect = OSError('offline')
        with self.assertRaises(SystemExit) as error:
            self.mod.pushMessage('hello')
        self.assertEqual(error.exception.code, 213)
        self.network.return_value.close.assert_called_once()
        self.assertFalse(list(self.home.rglob('*.json')))

    def test_cli(self):
        with patch.object(self.mod, 'pushMessage') as push, patch.object(sys, 'argv', ['pushover.py', 'hello']):
            self.assertEqual(self.mod.main(), 0)
            push.assert_called_once_with('hello', app_token='dropbox', title=self.mod.socket.gethostname())
            self.assertEqual(self.mod.main(['pushover.py', 'other', '--token', 'framepi', '--title', 'test']), 0)
            push.assert_called_with('other', app_token='framepi', title='test')

    def test_logger(self):
        import io
        path = self.home / 'test.log'
        path.write_text('old content')
        with patch.object(sys, 'stdout', io.StringIO()):
            first = self.real_logger(path)
            second = self.real_logger(path, DEBUG=True, TRACE=True, CLEAR_ON_START=True)
            try:
                for trace in (True, False):
                    second.TRACE = trace
                    for method in ('debug', 'info', 'warning', 'error', 'critical', 'exception'):
                        getattr(second, method)('test %s', method)
                third = self.real_logger(path, ALSO_STDOUT=False)
                third.info('file only')
                self.assertEqual(len(third.logger.handlers), 1)
                self.assertNotIn('old content', path.read_text())
                self.assertIn('file only', path.read_text())
            finally:
                for handler in first.logger.handlers[:]:
                    first.logger.removeHandler(handler)
                    handler.close()
        fresh = self.real_logger(self.home / 'fresh.log', CLEAR_ON_START=True, ALSO_STDOUT=False)
        for handler in fresh.logger.handlers[:]:
            fresh.logger.removeHandler(handler)
            handler.close()

    def test_script_entry(self):
        import runpy
        import io
        secrets = types.ModuleType('pushover_secrets')
        secrets.NAME_TOKENS = self.mod.NAME_TOKENS
        secrets.APP_TOKENS = self.mod.APP_TOKENS
        secrets.USER_KEY = self.mod.USER_KEY
        with patch.dict(sys.modules, {'pushover_secrets': secrets, 'http.client': self.mod.http.client, 'http': self.mod.http}), patch.object(sys, 'argv', ['pushover.py', 'entry']), patch.dict(os.environ, {'PUSHOVER_STORAGE': 'disabled'}), patch.object(sys, 'stdout', io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                runpy.run_path(str(Path(self.mod.__file__)), run_name='__main__')
        self.assertEqual(error.exception.code, 0)
        self.network.return_value.request.assert_called_once()

    def test_success_cleanup(self):
        self.mod.pushMessage('hello')
        self.network.assert_called_once_with('api.pushover.net:443', timeout=15)
        self.network.return_value.close.assert_called_once()
        self.network.return_value.getresponse.return_value.close.assert_called_once()

    def test_rejected_responses(self):
        path = self.seed()
        original = path.read_bytes()
        response = self.network.return_value.getresponse.return_value
        for status, body in [(400, b'{}'), (500, b'{}'), (200, b'{"status":0}'),
                             (200, b'[]'), (200, b'bad')]:
            with self.subTest(status=status, body=body):
                self.network.reset_mock()
                response.status = status
                response.read.return_value = body
                with self.assertRaises(SystemExit) as error:
                    self.mod.pushMessage('new')
                self.assertEqual(error.exception.code, 213)
                self.assertEqual(path.read_bytes(), original)
                self.network.return_value.close.assert_called_once()
                response.close.assert_called_once()

    def test_response_timeout(self):
        self.network.return_value.getresponse.side_effect = TimeoutError()
        with self.assertRaises(SystemExit) as error:
            self.mod.pushMessage('hello')
        self.assertEqual(error.exception.code, 213)
        self.network.return_value.close.assert_called_once()
        self.assertFalse(list(self.home.rglob('*.json')))

    def test_read_failure(self):
        response = self.network.return_value.getresponse.return_value
        response.read.side_effect = OSError('offline')
        with self.assertRaises(SystemExit):
            self.mod.pushMessage('hello')
        response.close.assert_called_once()
        self.network.return_value.close.assert_called_once()
        self.assertFalse(list(self.home.rglob('*.json')))

    def test_period_rollovers(self):
        from datetime import datetime
        for old, new in [(datetime(2025, 11, 1, 9), datetime(2026, 11, 1, 9)),
                         (datetime(2026, 11, 1, 9), datetime(2026, 11, 2, 9))]:
            with self.subTest(old=old, new=new), patch.object(self.mod, 'datetime') as clock:
                clock.now.return_value = old
                path = self.seed()
                self.mod.pushMessage('same')
                clock.now.return_value = new
                self.mod.pushMessage('same')
                data = json.loads(path.read_text())
                self.assertEqual(data['hour09'], 1)
                self.assertEqual(data['month11'], 1 if old.year != new.year else 3)
                self.assertEqual(data['hour_period'], new.strftime('%Y-%m-%dT%H'))

    def test_duplicate_reset(self):
        path = self.seed(duplicate_message=9)
        self.mod.pushMessage('new')
        self.assertEqual(json.loads(path.read_text())['duplicate_message'], 0)
        self.mod.pushMessage('new')
        self.assertEqual(json.loads(path.read_text())['duplicate_message'], 1)

    def test_suppressed_different_message_resets_duplicates(self):
        path = self.seed(duplicate_message=9, **{f'hour{self.mod.datetime.now().hour:02d}': 13})
        self.mod.pushMessage('new')
        self.assertEqual(json.loads(path.read_text())['duplicate_message'], 0)
        self.network.assert_not_called()

    def test_atomic_failure(self):
        path = self.seed()
        original = path.read_bytes()
        for operation in ('replace', 'fsync'):
            with patch.object(self.mod.os, operation, side_effect=OSError('failure')):
                with self.assertRaises(SystemExit) as error:
                    self.mod.pushMessage('new')
                self.assertEqual(error.exception.code, 213)
            self.assertEqual(path.read_bytes(), original)
            self.assertFalse(list(path.parent.glob('.pushover-*')))
        self.mod.pushMessage('new')
        self.assertEqual(json.loads(path.read_text())['last_message'], 'new')

    def test_concurrent_requests(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(self.mod.pushMessage, ['same'] * 8))
        self.network.return_value.request.assert_called_once()
        path = next(self.mod.metadata_directory().glob('*.json'))
        self.assertEqual(json.loads(path.read_text())['duplicate_message'], 7)

    def test_private_open_failure(self):
        path = self.home / 'private'
        with patch.object(self.mod.os, 'fchmod', side_effect=OSError('failure')):
            with self.assertRaises(OSError):
                self.mod.private_open(path, os.O_CREAT | os.O_WRONLY)

    def test_secure_migration(self):
        import stat
        path = self.seed()
        legacy = path.with_name('push_over_fake-frame_framepi.json')
        path.rename(legacy)
        self.mod.pushMessage('new')
        self.assertFalse(legacy.exists())
        self.assertEqual(json.loads(path.read_text())['last_message'], 'new')
        for item in self.home.rglob('push_over_*'):
            self.assertNotIn('fake-frame', item.name)
            self.assertEqual(stat.S_IMODE(item.stat().st_mode), 0o600)

    def test_help_no_token(self):
        import io
        output = io.StringIO()
        with patch.object(sys, 'stdout', output), patch.object(sys, 'argv', ['pushover.py', '--help']):
            with self.assertRaises(SystemExit) as error:
                self.mod.main()
        self.assertEqual(error.exception.code, 0)
        self.assertNotIn('fake-dropbox', output.getvalue())

    def test_generic_application_defaults(self):
        self.mod.NAME_TOKENS = {'generic': 'fake-frame'}
        self.mod.APP_TOKENS = {'fake-frame': 'generic'}
        self.mod.pushMessage('generic message')
        self.network.return_value.request.assert_called_once()
        with patch.object(self.mod, 'pushMessage') as push:
            self.mod.main(['pushover.py', 'hello'])
            push.assert_called_once_with('hello', app_token='generic', title=self.mod.socket.gethostname())
        os.environ['PUSHOVER_DEFAULT_APP'] = 'generic'
        self.assertEqual(self.mod.default_application('framepi'), 'generic')
        self.mod.NAME_TOKENS = {}
        del os.environ['PUSHOVER_DEFAULT_APP']
        self.assertIsNone(self.mod.default_application('framepi'))

    def test_cli_preserves_argv(self):
        original = sys.argv[:]
        with patch.object(self.mod, 'pushMessage'):
            self.mod.main(['pushover.py', 'hello'])
        self.assertEqual(sys.argv, original)

    def test_metadata_symlink_rejected(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                path = self.seed()
                target = self.home / 'outside.json'
                target.write_text('{}')
                target.chmod(0o644)
                path.unlink()
                link = path.with_name('push_over_fake-frame_framepi.json') if legacy else path
                link.symlink_to(target)
                with self.assertRaises(SystemExit) as error:
                    self.mod.pushMessage('new')
                self.assertEqual(error.exception.code, 123)
                self.assertEqual(target.stat().st_mode & 0o777, 0o644)
                self.assertEqual(target.read_text(), '{}')
                link.unlink()
        self.network.return_value.request.assert_not_called()

    def test_nonregular_file_rejected(self):
        path = self.home / 'fifo'
        os.mkfifo(path)
        with self.assertRaises(ValueError):
            self.mod.private_open(path, os.O_RDONLY)

    def test_help_configured_raw_token(self):
        import io
        os.environ['PUSHOVER_DEFAULT_APP'] = 'fake-frame'
        output = io.StringIO()
        with patch.object(sys, 'stdout', output), self.assertRaises(SystemExit):
            self.mod.main(['pushover.py', '--help'])
        self.assertNotIn('fake-frame', output.getvalue())

    def test_import_and_help_without_credentials(self):
        import io
        spec = importlib.util.spec_from_file_location('unconfigured_pushover', self.mod.__file__)
        fresh = importlib.util.module_from_spec(spec)
        with patch.object(self.mod.importlib, 'import_module', side_effect=AssertionError('Credential import forbidden')) as loader:
            spec.loader.exec_module(fresh)
            self.assertFalse(fresh._credentials_loaded)
            with patch.object(sys, 'stdout', io.StringIO()), self.assertRaises(SystemExit) as error:
                fresh.main(['pushover.py', '--help'])
            self.assertEqual(error.exception.code, 0)
            loader.assert_not_called()
            self.assertFalse(fresh._credentials_loaded)
        with self.assertRaises(AttributeError):
            getattr(fresh, 'nonexistent_attribute')
        self.network.assert_not_called()

    def test_legacy_attributes_load_on_access(self):
        spec = importlib.util.spec_from_file_location('unconfigured_pushover', self.mod.__file__)
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)
        self.assertFalse(fresh._credentials_loaded)
        self.assertEqual(fresh.USER_KEY, 'fake-user')
        self.assertEqual(fresh.NAME_TOKENS['framepi'], 'fake-frame')
        self.assertTrue(fresh._credentials_loaded)

    def test_explicit_configuration_and_user_override(self):
        from urllib.parse import parse_qs
        config = self.home / 'private.py'
        config.write_text("NAME_TOKENS = {'external': 'offline-external'}\n"
                          "APP_TOKENS = {'offline-external': 'external'}\n"
                          "USER_KEY = 'offline-recipient'\n", encoding='utf-8')
        self.mod._credentials_loaded = False
        os.environ['PUSHOVER_CONFIG_FILE'] = str(config)
        os.environ['PUSHOVER_STORAGE'] = 'disabled'
        self.mod.pushMessage('first')
        body = parse_qs(self.network.return_value.request.call_args.args[2])
        self.assertEqual(body['token'], ['offline-external'])
        self.assertEqual(body['user'], ['offline-recipient'])
        # Successful loading is cached; changing the file requires a restart.
        config.unlink()
        self.mod.pushMessage('second', 'external', 'offline-override', 'title', False)
        body = parse_qs(self.network.return_value.request.call_args.args[2])
        self.assertEqual(body['user'], ['offline-override'])
        self.assertEqual(body['title'], ['title'])

    def test_configuration_failure_sanitized_and_retryable(self):
        import io
        config = self.home / 'private.py'
        config.write_text("raise ValueError('private diagnostic')\n", encoding='utf-8')
        self.mod._credentials_loaded = False
        for path in ('', 'relative.py', str(self.home / 'missing.py'), str(self.home / 'wrong.txt'), str(config)):
            with self.subTest(path=path), patch.dict(os.environ, {'PUSHOVER_CONFIG_FILE': path}), patch.object(sys, 'stderr', io.StringIO()) as output:
                with self.assertRaises(SystemExit) as error:
                    self.mod.pushMessage('not sent')
                self.assertEqual(error.exception.code, 213)
                self.assertEqual(output.getvalue(), 'Unable to load Pushover credentials\n')
                self.assertFalse(self.mod._credentials_loaded)
        with patch.dict(os.environ, {'PUSHOVER_CONFIG_FILE': str(config)}), patch.object(sys, 'stderr', io.StringIO()) as output:
            self.assertEqual(self.mod.main(['pushover.py', 'not sent']), 213)
            self.assertEqual(output.getvalue(), 'Unable to load Pushover credentials\n')
        self.network.assert_not_called()
        self.mod.pushMessage('retry with legacy configuration')
        self.network.return_value.request.assert_called_once()

    def test_missing_legacy_and_incomplete_config(self):
        import io
        self.mod._credentials_loaded = False
        with patch.object(self.mod.importlib, 'import_module', side_effect=ModuleNotFoundError('private diagnostic')), patch.object(sys, 'stderr', io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                self.mod.pushMessage('not sent')
            self.assertEqual(error.exception.code, 213)
        config = self.home / 'private.py'
        config.write_text('NAME_TOKENS = {}\n', encoding='utf-8')
        os.environ['PUSHOVER_CONFIG_FILE'] = str(config)
        with self.assertRaisesRegex(RuntimeError, '^Unable to load Pushover credentials$'):
            self.mod._load_credentials()
        self.network.assert_not_called()

    def test_unavailable_config_loader(self):
        config = self.home / 'private.py'
        config.touch()
        os.environ['PUSHOVER_CONFIG_FILE'] = str(config)
        self.mod._credentials_loaded = False
        for spec in (None, types.SimpleNamespace(loader=None)):
            with patch.object(self.mod.importlib.util, 'spec_from_file_location', return_value=spec):
                with self.assertRaisesRegex(RuntimeError, '^Unable to load Pushover credentials$'):
                    self.mod._load_credentials()
        self.network.assert_not_called()
