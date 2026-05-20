# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false

"""OpenTelemetry Logs API helpers (replaces felix_logger get_logger / logging_context)."""

from __future__ import annotations

import contextlib
import contextvars
from collections.abc import Iterator
from typing import Any

from opentelemetry._logs import get_logger as otel_get_logger
from opentelemetry._logs.severity import SeverityNumber

_log_context: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "otel_log_context", default=None
)


def _merge_attrs(**attrs: Any) -> dict[str, Any]:
    base = dict(_log_context.get() or {})
    base.update(attrs)
    return base


def _attr_value(value: Any) -> str | bool | int | float | bytes:
    if isinstance(value, (str, bool, int, float, bytes)):
        return value
    return str(value)


class OtelLogger:
    """Thin wrapper so call sites can use `.info(msg, **attrs)` like structured logging."""

    def __init__(self, name: str) -> None:
        self._logger = otel_get_logger(name)

    def _emit(
        self,
        severity_number: SeverityNumber,
        severity_text: str,
        body: str,
        **attrs: Any,
    ) -> None:
        merged = _merge_attrs(**attrs)
        self._logger.emit(
            severity_number=severity_number,
            severity_text=severity_text,
            body=body,
            attributes={k: _attr_value(v) for k, v in merged.items()},
        )

    def debug(self, body: str, **attrs: Any) -> None:
        self._emit(SeverityNumber.DEBUG, "DEBUG", body, **attrs)

    def info(self, body: str, **attrs: Any) -> None:
        self._emit(SeverityNumber.INFO, "INFO", body, **attrs)

    def warning(self, body: str, **attrs: Any) -> None:
        self._emit(SeverityNumber.WARN, "WARN", body, **attrs)

    def error(self, body: str, **attrs: Any) -> None:
        self._emit(SeverityNumber.ERROR, "ERROR", body, **attrs)


def get_logger(name: str) -> OtelLogger:
    return OtelLogger(name)


@contextlib.contextmanager
def logging_context(**attrs: Any) -> Iterator[None]:
    prev = _log_context.get()
    token = _log_context.set({**(prev or {}), **attrs})
    try:
        yield
    finally:
        _log_context.reset(token)
