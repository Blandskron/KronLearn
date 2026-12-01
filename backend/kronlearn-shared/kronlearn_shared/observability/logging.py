"""Logging estructurado en formato JSON con trace_id."""

import json
import logging
from datetime import datetime, timezone

from kronlearn_shared.observability.tracing import get_trace_id


class JsonFormatter(logging.Formatter):
    """Formateador JSON para logs de microservicios KronLearn."""

    def __init__(self, service_name: str) -> None:
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": self.service_name,
            "logger": record.name,
            "message": record.getMessage(),
            "trace_id": get_trace_id(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_json_logging(service_name: str, level: int = logging.INFO) -> None:
    """Configura el root logger con formato JSON estructurado."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter(service_name))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
