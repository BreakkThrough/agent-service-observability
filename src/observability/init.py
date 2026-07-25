"""Observability facade — single entry point for init / shutdown.

Lazy: does nothing unless OTEL_EXPORTER_OTLP_ENDPOINT is set.
Idempotent: safe under reload / double-import.
Shutdown: flushes batched exporters so the last telemetry is not dropped.
"""

from __future__ import annotations

import logging
import socket
import uuid
from typing import TYPE_CHECKING, Callable

from opentelemetry.sdk.resources import Resource

from src.config import (
    OTEL_EXPORTER_OTLP_ENDPOINT,
    OTEL_EXPORTER_OTLP_INSECURE,
    SERVICE_NAME,
    SERVICE_VERSION,
)
from src.observability.logging_setup import setup_logging
from src.observability.metrics import setup_metrics
from src.observability.tracing import setup_tracing

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)

_shutdown_callbacks: list[Callable[[], None]] = []
_initialized = False


def init_observability(app: FastAPI | None = None) -> bool:
    """Wire traces, metrics, and logs. Returns True if OTel was activated."""
    global _initialized

    if _initialized:
        return True

    endpoint = (OTEL_EXPORTER_OTLP_ENDPOINT or "").strip()
    if not endpoint:
        logging.basicConfig(level=logging.INFO)
        logger.info(
            "OTEL_EXPORTER_OTLP_ENDPOINT unset — observability SDK disabled",
        )
        return False

    resource = _build_resource()
    insecure = OTEL_EXPORTER_OTLP_INSECURE

    logger_provider = setup_logging(
        resource=resource,
        otlp_endpoint=endpoint,
        insecure=insecure,
    )
    _shutdown_callbacks.append(logger_provider.shutdown)

    meter_provider = setup_metrics(
        resource=resource,
        otlp_endpoint=endpoint,
        insecure=insecure,
    )
    if meter_provider is not None:
        _shutdown_callbacks.append(meter_provider.shutdown)
        _mount_prometheus_endpoint(app)

    tracer_provider = setup_tracing(
        resource=resource,
        otlp_endpoint=endpoint,
        insecure=insecure,
        app=app,
    )
    if tracer_provider is not None:
        _shutdown_callbacks.append(tracer_provider.shutdown)

    _initialized = True
    logger.info(
        "Observability initialized",
        extra={"service.name": SERVICE_NAME, "otel.endpoint": endpoint},
    )
    return True


def shutdown_observability() -> None:
    """Flush and shut down providers in reverse order of registration."""
    global _initialized

    while _shutdown_callbacks:
        callback = _shutdown_callbacks.pop()
        try:
            callback()
        except Exception:
            logger.exception("Observability shutdown callback failed")

    _initialized = False


def _build_resource() -> Resource:
    instance_id = (
        f"{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
    )
    return Resource.create(
        {
            "service.name": SERVICE_NAME,
            "service.version": SERVICE_VERSION,
            "service.instance.id": instance_id,
        }
    )


def _mount_prometheus_endpoint(app: FastAPI | None) -> None:
    if app is None:
        return
    for route in app.routes:
        path = getattr(route, "path", None)
        if path in {"/metrics", "/metrics/"}:
            return

    from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, generate_latest
    from starlette.responses import PlainTextResponse, Response

    async def prometheus_metrics():
        # Explicit route avoids Starlette mount's /metrics → /metrics/ redirect,
        # which breaks many Prometheus scrape configs.
        payload = generate_latest(REGISTRY)
        return Response(content=payload, media_type=CONTENT_TYPE_LATEST)

    app.add_api_route(
        "/metrics",
        prometheus_metrics,
        methods=["GET"],
        include_in_schema=False,
        response_class=PlainTextResponse,
    )
