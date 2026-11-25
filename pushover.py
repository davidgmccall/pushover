# -*- coding: utf-8 -*-
import argparse
import http.client
import json
import logging
import os
import socket
import sys
import urllib
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from pushover_secrets import APP_TOKENS, NAME_TOKENS, USER_KEY

HOUR_MAX = 13
MONTH_MAX = 10000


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

    def info(self, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        self.logger.info(message, *args, **kwargs)
        self.flush()

    def warning(self, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        self.logger.warning(message, *args, **kwargs)
        self.flush()

    def error(self, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        self.logger.error(message, *args, **kwargs)
        self.flush()

    def debug(self, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        self.logger.debug(message, *args, **kwargs)
        self.flush()

    def exception(self, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        self.logger.exception(message, *args, **kwargs)
        self.flush()

    def critical(self, message, *args, **kwargs):
        if self.TRACE:
            kwargs["stack_info"] = True
        self.logger.critical(message, *args, **kwargs)
        self.flush()


def pushMessage(
    message,
    app_token=NAME_TOKENS["framepi"],
    user_key=USER_KEY,
    title=socket.gethostname(),
    exit_too_many_duplicates=True,
):
    try:
        if app_token not in APP_TOKENS and app_token in NAME_TOKENS:
            app_token = NAME_TOKENS[app_token]

        log_filename = os.path.join(
            Path.home(), ".logs", f"push_over_{app_token}_{APP_TOKENS[app_token]}.log"
        )
        logger = PushOverUnbufferedLogger(log_filename)

        app_meta_data_filename = os.path.join(
            Path.home(),
            "Dropbox",
            "Environment",
            "hosts",
            f"push_over_{app_token}_{APP_TOKENS[app_token]}.json",
        )

        app_meta_data = None
        try:
            with open(app_meta_data_filename, encoding="utf-8") as json_data:
                app_meta_data = json.load(json_data)
        # pylint: disable=broad-exception-caught
        except Exception as e:
            logger.exception(e)
            sys.exit(123)

        now = datetime.now()
        month = now.month
        month_str = f"month{month:02d}"
        hour = now.hour
        hour_str = f"hour{hour:02d}"

        if app_meta_data is None or month_str not in app_meta_data:
            app_meta_data = {
                month_str: 0,
                hour_str: 0,
                "last_message": "",
                "duplicate_message": 0,
                "over_hour": 0,
                "over_month": 0,
            }

        if hour_str not in app_meta_data:
            app_meta_data[hour_str] = 0
            app_meta_data["last_message"] = ""
            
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
            app_meta_data[hour_str] += 1
            app_meta_data[month_str] += 1
            app_meta_data["last_message"] = message

            logger.info(
                f"Sent message[#{hour_count + 1},#{month_count + 1}]: title='''{title}''': '''{message}'''"
            )

            conn = http.client.HTTPSConnection("api.pushover.net:443")
            if len(message) > 1024:
                message = f"{message[0:510]}⋯⋯⋯{message[-510:]}"
            if len(title) > 246:
                title = f"{title[0:121]}⋯⋯⋯{title[-121:]}"
            conn.request(
                "POST",
                "/1/messages.json",
                urllib.parse.urlencode(
                    {
                        "token": app_token,
                        "user": user_key,
                        "title": title,
                        "message": message,
                    }
                ),
                {"Content-type": "application/x-www-form-urlencoded"},
            )
            response = conn.getresponse()
            logger.info(f"Response: {response.status} {response.reason}")

        else:
            if message == last_message:
                logger.info(f"Repeated message: '{message}', title: '{title}' #{app_meta_data['duplicate_message']} {exit_too_many_duplicates}")
                app_meta_data["duplicate_message"] += 1
                if exit_too_many_duplicates and app_meta_data["duplicate_message"] >= 10:
                    sys.exit(255)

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

        with open(app_meta_data_filename, "w", encoding="utf-8") as json_data:
            json.dump(app_meta_data, json_data, ensure_ascii=False, indent=4)
    except Exception as _e:
        sys.exit(213)


def main(argv=None):
    if argv is not None:
        sys.argv = argv

    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("message", help="Message to post")
    parser.add_argument("--token", default=NAME_TOKENS["dropbox"], help="App token")
    parser.add_argument("--title", default=socket.gethostname(), help="Message title")

    args = parser.parse_args()

    pushMessage(args.message, app_token=args.token, title=args.title)

    return 0


if __name__ == "__main__":
    sys.exit(main())
