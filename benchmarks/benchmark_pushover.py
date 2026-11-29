#!/usr/bin/env python3
"""Offline notification benchmark; never imports personal credentials."""
import argparse
import contextlib
import http.client
import io
import logging
import os
from pathlib import Path
import socket
import sys
import tempfile
import time
import tracemalloc
import types
from unittest.mock import patch


def forbidden(*args, **kwargs):
    raise AssertionError('Live network forbidden')


class Response:
    status = 200
    def read(self): return b'{"status": 1}'
    def close(self): pass


class Connection:
    requests = 0
    def __init__(self, *args, **kwargs): pass
    def request(self, *args, **kwargs): Connection.requests += 1
    def getresponse(self): return Response()
    def close(self): pass


def fd_count():
    path = Path('/proc/self/fd')
    return len(list(path.iterdir())) if path.is_dir() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iterations', type=int, default=500)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error('iterations must be positive')
    secrets = types.ModuleType('pushover_secrets')
    secrets.NAME_TOKENS = {'benchmark': 'offline-token'}
    secrets.APP_TOKENS = {'offline-token': 'benchmark'}
    secrets.USER_KEY = 'offline-user'
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
        stack.enter_context(patch.dict(sys.modules, {'pushover_secrets': secrets}))
        stack.enter_context(patch.dict(os.environ, {'PUSHOVER_STORAGE': 'local', 'XDG_STATE_HOME': tmp}, clear=True))
        stack.enter_context(patch.object(Path, 'home', return_value=Path(tmp)))
        stack.enter_context(patch.object(http.client, 'HTTPSConnection', Connection))
        for name in ('connect', 'connect_ex', 'sendto'):
            stack.enter_context(patch.object(socket.socket, name, forbidden))
        stack.enter_context(patch.object(socket, 'getaddrinfo', forbidden))
        import pushover
        for mode in ('local', 'disabled'):
            os.environ['PUSHOVER_STORAGE'] = mode
            for duplicate in (False, True) if mode == 'local' else (False,):
                # Lift local limits only in this isolated benchmark.
                pushover.HOUR_MAX = pushover.MONTH_MAX = args.iterations * 4 + 100
                with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink):
                    pushover.pushMessage('warmup')
                    before = fd_count()
                    start_requests = Connection.requests
                    tracemalloc.start()
                    start = time.perf_counter()
                    for i in range(args.iterations):
                        pushover.pushMessage('repeat' if duplicate else f'message-{i}', exit_too_many_duplicates=False)
                    elapsed = time.perf_counter() - start
                    current, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    after = fd_count()
                sent = Connection.requests - start_requests
                assert sent == (1 if duplicate else args.iterations), (mode, sent)
                if before is not None and after != before:
                    raise RuntimeError(f'File descriptor count changed: {before} -> {after}')
                print(f'{mode:8} {"duplicate" if duplicate else "unique":9} {elapsed:.3f}s  {args.iterations/elapsed:.1f} calls/s  peak={peak/1024:.1f} KiB retained={current/1024:.1f} KiB  fd={before}->{after}  mocked requests={sent}')
        for logger in logging.Logger.manager.loggerDict.values():
            if isinstance(logger, logging.Logger) and logger.name.startswith('pushover.'):
                for handler in logger.handlers[:]:
                    logger.removeHandler(handler)
                    handler.close()


if __name__ == '__main__':
    main()
