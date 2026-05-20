"""One JSON object per line on stdout for stdlib, uvicorn, and app loggers."""

from __future__ import annotations

import logging
import logging.config
from typing import Any


class _TraceContextFilter(logging.Filter):
    """Inject trace_id and span_id from the active OpenTelemetry span (empty if none).

    Drops dotted trace keys OTel may attach to the LogRecord so merge_record_extra does not
    emit duplicate trace.id / span.id alongside our underscore fields (renamed to trace.id /
    span.id by JsonFormatter.rename_fields).
    """

    _POP_KEYS = frozenset({"trace.id", "span.id"})

    def filter(self, record: logging.LogRecord) -> bool:
        trace_id, span_id = "", ""
        try:
            from opentelemetry import trace as otel_trace

            ctx = otel_trace.get_current_span().get_span_context()
            if ctx.is_valid:
                trace_id = format(ctx.trace_id, "032x")
                span_id = format(ctx.span_id, "016x")
        except Exception:
            pass
        for k in self._POP_KEYS:
            record.__dict__.pop(k, None)
        record.trace_id = trace_id
        record.span_id = span_id
        return True


def _logging_dict(level_name: str) -> dict[str, Any]:
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "trace_context": {
                "()": "src.json_logging._TraceContextFilter",
            },
        },
        "formatters": {
            "json": {
                "()": "pythonjsonlogger.json.JsonFormatter",
                "format": "%(asctime)s %(name)s %(levelname)s %(message)s %(trace_id)s %(span_id)s",
                # NR log UI expects `level`; OTel semconv uses trace.id / span.id (not trace_id).
                "rename_fields": {
                    "levelname": "level",
                    "trace_id": "trace.id",
                    "span_id": "span.id",
                },
            },
        },
        "handlers": {
            "stdout": {
                "class": "logging.StreamHandler",
                "formatter": "json",
                "filters": ["trace_context"],
                "stream": "ext://sys.stdout",
            },
        },
        "loggers": {
            "uvicorn": {"handlers": ["stdout"], "level": level_name, "propagate": False},
            "uvicorn.error": {"handlers": ["stdout"], "level": level_name, "propagate": False},
            "uvicorn.access": {"handlers": ["stdout"], "level": level_name, "propagate": False},
        },
        "root": {"handlers": ["stdout"], "level": level_name},
    }


def configure_stdout_json_logging(*, level: int = logging.INFO) -> None:
    logging.config.dictConfig(_logging_dict(logging.getLevelName(level)))