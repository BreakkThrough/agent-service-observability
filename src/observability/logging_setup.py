"""Structured logging: JSON stdout + OTel LoggingHandler.

Stdout JSON lets operators ``docker compose logs | grep <trace_id>``.
The OTel handler ships the same records through the Collector pipeline.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource

from src.observability.context import RequestContext


class ContextFilter(logging.Filter):
    """Inject request + active-span correlation fields into every LogRecord."""

    def filter(self, record: logging.LogRecord) -> bool:
        ctx = RequestContext.get()
        record.task_id = ctx.task_id or ""  # type: ignore[attr-defined]
        record.tenant_id = ctx.tenant_id or ""  # type: ignore[attr-defined]
        record.priority = ctx.priority or ""  # type: ignore[attr-defined]
        record.stage = ctx.stage or ""  # type: ignore[attr-defined]

        span = trace.get_current_span()
        span_ctx = span.get_span_context()
        if span_ctx.is_valid:
            record.trace_id = format(span_ctx.trace_id, "032x")  # type: ignore[attr-defined]
            record.span_id = format(span_ctx.span_id, "016x")  # type: ignore[attr-defined]
        else:
            record.trace_id = ""  # type: ignore[attr-defined]
            record.span_id = ""  # type: ignore[attr-defined]
        return True


class JsonFormatter(logging.Formatter):
    """Compact single-line JSON for container log drivers."""

    _RESERVED = {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "message", "taskName",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "task_id": getattr(record, "task_id", ""),
            "tenant_id": getattr(record, "tenant_id", ""),
            "priority": getattr(record, "priority", ""),
            "stage": getattr(record, "stage", ""),
            "trace_id": getattr(record, "trace_id", ""),
            "span_id": getattr(record, "span_id", ""),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        # Extra fields passed via logger.info("...", extra={...})
        for key, value in record.__dict__.items():
            if key in self._RESERVED or key in payload:
                continue
            if key.startswith("_"):
                continue
            payload[key] = value

        return json.dumps(payload, default=str, ensure_ascii=False)


def setup_logging(
    *,
    resource: Resource,
    otlp_endpoint: str,
    insecure: bool,
    level: int = logging.INFO,
) -> LoggerProvider:
    """Attach JSON stdout + OTel handlers to the root logger (idempotent)."""
    root = logging.getLogger()
    context_filter = ContextFilter()

    if not any(isinstance(f, ContextFilter) for f in root.filters):
        root.addFilter(context_filter)

    if not any(isinstance(h, logging.StreamHandler) and
               isinstance(h.formatter, JsonFormatter) for h in root.handlers):
        stream = logging.StreamHandler(sys.stdout)
        stream.setFormatter(JsonFormatter())
        stream.addFilter(context_filter)
        root.addHandler(stream)

    root.setLevel(level)

    provider = LoggerProvider(resource=resource)
    exporter = OTLPLogExporter(endpoint=otlp_endpoint, insecure=insecure)
    provider.add_log_record_processor(BatchLogRecordProcessor(exporter))

    # Avoid stacking duplicate OTel handlers on reload.
    if not any(isinstance(h, LoggingHandler) for h in root.handlers):
        otel_handler = LoggingHandler(level=level, logger_provider=provider)
        otel_handler.addFilter(context_filter)
        root.addHandler(otel_handler)

    # Quiet noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("opentelemetry").setLevel(logging.WARNING)

    return provider
