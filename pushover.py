# -*- coding: utf-8 -*-
import argparse
import hashlib
import importlib
import importlib.util
import re
import stat
import fcntl
import tempfile
import threading
import http.client
import json
import logging
import os
import socket
import sys
import urllib.parse
from contextlib import closing, ExitStack
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Resolve private configuration only when it is first needed.
_credentials_loaded = False
_credentials_lock = threading.Lock()
_DEFAULT_USER_KEY = object()
_CREDENTIAL_NAMES = ("APP_TOKENS", "NAME_TOKENS", "USER_KEY")


def _load_credentials():
    global _credentials_loaded, APP_TOKENS, NAME_TOKENS, USER_KEY
    with _credentials_lock:
        if _credentials_loaded:
            return
        try:
            configured = os.environ.get("PUSHOVER_CONFIG_FILE")
            if configured is None:
                secrets = importlib.import_module("pushover_secrets")
            else:
                path = Path(configured).expanduser()
                if not path.is_absolute() or path.suffix != ".py" or not path.is_file():
                    raise ValueError("Expected an absolute path to a Python configuration file")
                spec = importlib.util.spec_from_file_location("_pushover_private_config", path)
                if spec is None or spec.loader is None:
                    raise ValueError("Unable to load Python configuration file")
                secrets = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(secrets)
            values = tuple(getattr(secrets, name) for name in _CREDENTIAL_NAMES)
        except Exception:
            # Configuration errors can contain credentials; do not expose their text.
            raise RuntimeError("Unable to load Pushover credentials") from None
        APP_TOKENS, NAME_TOKENS, USER_KEY = values
        _credentials_loaded = True


def __getattr__(name):
    """Preserve explicit access to the legacy credential attributes."""
    if name not in _CREDENTIAL_NAMES:
        raise AttributeError(name)
    _load_credentials()
    return globals()[name]

HOUR_MAX = 13
MONTH_MAX = 10000
NETWORK_TIMEOUT = 15


class PushOverUnbufferedLogger:
    logger = None
    log_handler = None

    def __init__(
        self, logFile, DEBUG=False, TRACE=False, ALSO_STDOUT=True, CLEAR_ON_START=False
    ):
        self.TRACE = TRACE
        self.logger = logging.getLogger(
            f"{__name__}.{os.path.abspath(logFile)}"
        )
        self.logger.propagate = False
        level = logging.DEBUG if DEBUG else logging.INFO
        self.logger.setLevel(level)

        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
            handler.close()

        if CLEAR_ON_START and os.path.exists(logFile):
            os.remove(logFile)

        log_formatter = logging.Formatter("%(asctime)s %(levelname)9s %(message)s")
        self.log_handler = RotatingFileHandler(
            logFile, mode="a", maxBytes=5 * 1024 * 1024,
            backupCount=2, encoding="utf-8", delay=0,
        )
        self.log_handler.setFormatter(log_formatter)
        self.log_handler.setLevel(level)
        self.logger.addHandler(self.log_handler)
        if ALSO_STDOUT:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(level)
            self.logger.addHandler(console_handler)

    def flush(self):
        for h in self.logger.handlers:
            h.flush()

    def _log(self, method, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        method(message, *args, **kwargs)
        self.flush()

    def info(self, message, *args, **kwargs):
        self._log(self.logger.info, message, *args, **kwargs)

    def warning(self, message, *args, **kwargs):
        self._log(self.logger.warning, message, *args, **kwargs)

    def error(self, message, *args, **kwargs):
        self._log(self.logger.error, message, *args, **kwargs)

    def debug(self, message, *args, **kwargs):
        self._log(self.logger.debug, message, *args, **kwargs)

    def exception(self, message, *args, **kwargs):
        self._log(self.logger.exception, message, *args, **kwargs)

    def critical(self, message, *args, **kwargs):
        self._log(self.logger.critical, message, *args, **kwargs)

def metadata_directory():
    """Resolve storage at call time; preserve existing Dropbox installations."""
    mode = os.environ.get("PUSHOVER_STORAGE", "auto").lower()
    legacy = Path.home() / "Dropbox" / "Environment" / "hosts"
    local = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "pushover"
    if mode == "disabled":
        return None
    if mode == "local":
        return local
    if mode == "shared":
        return Path(os.environ["PUSHOVER_METADATA_DIR"]).expanduser()
    if mode == "auto":
        return legacy if legacy.is_dir() else local
    raise ValueError(f"Unknown PUSHOVER_STORAGE mode: {mode}")


def write_metadata(path, data):
    """Replace state atomically, leaving the previous file intact on failure."""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".pushover-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(data, stream, ensure_ascii=False, indent=4)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def state_stem(token, name):
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", name)[:48]
    digest = hashlib.sha256(token.encode()).hexdigest()[:24]
    return f"push_over_{safe}_{digest}"


def private_open(path, flags):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Expected a regular file")
        os.fchmod(fd, 0o600)
        return fd
    except BaseException:
        os.close(fd)
        raise


def migrate_metadata(path, legacy):
    if not path.exists() and legacy.exists():
        os.close(private_open(legacy, os.O_RDONLY))
        os.replace(legacy, path)



def send_notification(app_token, user_key, title, message, logger):
    try:
        with closing(http.client.HTTPSConnection(
            "api.pushover.net:443", timeout=NETWORK_TIMEOUT
        )) as conn:
            conn.request(
                "POST", "/1/messages.json",
                urllib.parse.urlencode({
                    "token": app_token, "user": user_key,
                    "title": title, "message": message,
                }),
                {"Content-type": "application/x-www-form-urlencoded"},
            )
            with closing(conn.getresponse()) as response:
                logger.info(f"Response: {response.status}")
                if response.status != 200:
                    raise ValueError("Pushover HTTP rejection")
                payload = json.loads(response.read())
                if not isinstance(payload, dict) or payload.get("status") != 1:
                    raise ValueError("Pushover API rejection")
    except Exception as error:
        # Avoid logging response bodies or exception text containing credentials.
        logger.error("Pushover request failed: %s", type(error).__name__)
        raise



def default_application(preferred):
    """Keep legacy defaults, with a configurable or first registered alias."""
    _load_credentials()
    return os.environ.get("PUSHOVER_DEFAULT_APP") or (
        preferred if preferred in NAME_TOKENS else next(iter(NAME_TOKENS), None)
    )


def pushMessage(
    message,
    app_token=None,
    user_key=_DEFAULT_USER_KEY,
    title=socket.gethostname(),
    exit_too_many_duplicates=True,
):
    try:
        _load_credentials()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        sys.exit(213)
    if user_key is _DEFAULT_USER_KEY:
        user_key = USER_KEY
    try:
        if app_token is None:
            app_token = default_application("framepi")
        if app_token not in APP_TOKENS and app_token in NAME_TOKENS:
            app_token = NAME_TOKENS[app_token]

        log_dir = Path.home() / ".logs"
        log_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        name = APP_TOKENS[app_token]
        stem = state_stem(app_token, name)
        log_filename = log_dir / f"{stem}.log"
        os.close(private_open(log_filename, os.O_CREAT | os.O_WRONLY))
        logger = PushOverUnbufferedLogger(log_filename)

        directory = metadata_directory()
        app_meta_data_filename = None
        app_meta_data = None
        with ExitStack() as stack:
            if directory is not None:
                directory.mkdir(mode=0o700, parents=True, exist_ok=True)
                app_meta_data_filename = directory / f"{stem}.json"
                lock = stack.enter_context(os.fdopen(private_open(app_meta_data_filename.with_suffix(".lock"), os.O_CREAT | os.O_WRONLY), "a"))
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                try:
                    migrate_metadata(app_meta_data_filename, directory / f"push_over_{app_token}_{name}.json")
                    with os.fdopen(private_open(app_meta_data_filename, os.O_RDONLY), encoding="utf-8") as json_data:
                        app_meta_data = json.load(json_data)
                except FileNotFoundError:
                    pass
                except Exception as e:
                    logger.error("Metadata load failed: %s", type(e).__name__)
                    sys.exit(123)

            now = datetime.now()
            month = now.month
            month_str = f"month{month:02d}"
            hour = now.hour
            hour_str = f"hour{hour:02d}"

            month_period = now.strftime("%Y-%m")
            hour_period = now.strftime("%Y-%m-%dT%H")
            if (app_meta_data is None or month_str not in app_meta_data
                    or app_meta_data.get("month_period", month_period) != month_period):
                app_meta_data = {
                    month_str: 0,
                    hour_str: 0,
                    "last_message": "",
                    "duplicate_message": 0,
                    "over_hour": 0,
                    "over_month": 0,
                }

            if (hour_str not in app_meta_data
                    or app_meta_data.get("hour_period", hour_period) != hour_period):
                app_meta_data[hour_str] = 0
                app_meta_data["last_message"] = ""
                app_meta_data["duplicate_message"] = 0
                app_meta_data["over_hour"] = 0

            app_meta_data["month_period"] = month_period
            app_meta_data["hour_period"] = hour_period
            duplicate_exit = False
            for i in range(24):
                hour_del = f"hour{i:02d}"
                if i != hour and hour_del in app_meta_data:
                    del app_meta_data[hour_del]

            hour_count = app_meta_data[hour_str]
            month_count = app_meta_data[month_str]
            last_message = app_meta_data["last_message"]
            if (
                message != last_message
                and hour_count < HOUR_MAX
                and month_count < MONTH_MAX
            ):
                original_message = message
                if len(message) > 1024:
                    message = f"{message[0:510]}⋯⋯⋯{message[-510:]}"
                if len(title) > 246:
                    title = f"{title[0:121]}⋯⋯⋯{title[-121:]}"
                send_notification(app_token, user_key, title, message, logger)

                app_meta_data[hour_str] += 1
                app_meta_data[month_str] += 1
                app_meta_data["last_message"] = original_message
                app_meta_data["duplicate_message"] = 0
                logger.info(
                    f"Sent message[#{hour_count + 1},#{month_count + 1}]: title='''{title}''': '''{message}'''"
                )

            else:
                if message == last_message:
                    logger.info(f"Repeated message: '{message}', title: '{title}' #{app_meta_data['duplicate_message']} {exit_too_many_duplicates}")
                    app_meta_data["duplicate_message"] += 1
                    if exit_too_many_duplicates and app_meta_data["duplicate_message"] >= 10:
                        duplicate_exit = True
                else:
                    app_meta_data["duplicate_message"] = 0

                if hour_count >= HOUR_MAX:
                    logger.info(
                        f"Hour count {hour_count + app_meta_data['over_hour']} >= {HOUR_MAX}, title: '{title}', message: '{message}'"
                    )
                    app_meta_data["over_hour"] += 1

                if month_count >= MONTH_MAX:
                    logger.info(
                        f"Month count {month_count + app_meta_data['over_month']} >= {MONTH_MAX}, title: '{title}', message: '{message}'"
                    )
                    app_meta_data["over_month"] += 1

                app_meta_data["last_message"] = message

            if app_meta_data_filename is not None:
                write_metadata(app_meta_data_filename, app_meta_data)
            if duplicate_exit:
                sys.exit(255)
    except Exception:
        sys.exit(213)


def main(argv=None):
    parser = argparse.ArgumentParser(
        formatter_class=argparse.HelpFormatter
    )
    parser.add_argument("message", help="Message to post")
    parser.add_argument("--token", default=None, help="Application alias or token (configured default)", metavar="APP")
    parser.add_argument("--title", default=socket.gethostname(), help="Message title")

    args = parser.parse_args(None if argv is None else argv[1:])

    if args.token is None:
        try:
            args.token = default_application("dropbox")
        except RuntimeError as error:
            print(str(error), file=sys.stderr)
            return 213
    pushMessage(args.message, app_token=args.token, title=args.title)

    return 0


if __name__ == "__main__":
    sys.exit(main())
