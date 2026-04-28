import logging
import os
import json
import contextvars
from logging.handlers import RotatingFileHandler

_FORMAT = "%(asctime)s [%(levelname)s] %(name)s [%(request_id)s]: %(message)s"

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record):
        d = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "request_id": record.request_id,
            "message": record.getMessage(),
        }
        if record.exc_info:
            d["exception"] = self.formatException(record.exc_info)
        return json.dumps(d)


def configure_logging():
    root = logging.getLogger()
    if root.handlers:
        return

    root.setLevel(logging.INFO)
    rid_filter = RequestIdFilter()

    if os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(JsonFormatter())
        stream_handler.addFilter(rid_filter)
        root.addHandler(stream_handler)
    else:
        formatter = logging.Formatter(_FORMAT)

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        stream_handler.addFilter(rid_filter)
        root.addHandler(stream_handler)

        file_handler = RotatingFileHandler(
            "chatbot.log", maxBytes=1_000_000, backupCount=5
        )
        file_handler.setFormatter(formatter)
        file_handler.addFilter(rid_filter)
        root.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
