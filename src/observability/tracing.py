"""Tracing setup — TracerProvider + OTLP export + framework instrumentors.

Application modules import only ``opentelemetry.trace`` (API). Vendor choice
lives in the Collector, not here.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Tracer

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)

_TRACER_NAME = "agent-platform"


def get_tracer(name: str = _TRACER_NAME) -> Tracer:
    """Return a tracer from the global provider (no-op until setup runs)."""
    return trace.get_tracer(name)


def is_tracing_configured() -> bool:
    return isinstance(trace.get_tracer_provider(), TracerProvider)


def setup_tracing(
    *,
    resource: Resource,
    otlp_endpoint: str,
    insecure: bool,
    app: FastAPI | None = None,
    excluded_urls: str = "/metrics,/health",
) -> TracerProvider | None:
    """Configure tracing once. Returns the provider, or None if already set."""
    if is_tracing_configured():
        logger.debug("TracerProvider already configured; skipping setup")
        return None

    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=insecure)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    if app is not None:
        _instrument_fastapi(app, provider, excluded_urls)

    # httpx: instrument the shared AsyncClient in llm_client (not globally)
    # to avoid double-wrapping and keep propagation scoped to LLM calls.
    logger.info("Tracing configured → OTLP %s", otlp_endpoint)
    return provider


def _instrument_fastapi(
    app: FastAPI,
    provider: TracerProvider,
    excluded_urls: str,
) -> None:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    if getattr(app, "_is_instrumented_by_opentelemetry", False):
        return
    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=provider,
        excluded_urls=excluded_urls,
    )
