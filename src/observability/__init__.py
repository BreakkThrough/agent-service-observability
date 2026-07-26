"""Vendor-neutral observability for the agent platform.

Public API — prefer importing from this package root:

    from src.observability import init_observability, get_metrics, get_tracer
"""

from src.observability.attributes import (
    GenAiValues,
    MetricLabel,
    MetricName,
    PipelineStage,
    SpanAttr,
)
from src.observability.context import RequestContext, RequestContextSnapshot
from src.observability.init import init_observability, shutdown_observability
from src.observability.metrics import MetricsRegistry, get_metrics, register_collection_size_reader
from src.observability.tracing import get_tracer

__all__ = [
    "GenAiValues",
    "MetricLabel",
    "MetricName",
    "MetricsRegistry",
    "PipelineStage",
    "RequestContext",
    "RequestContextSnapshot",
    "SpanAttr",
    "get_metrics",
    "get_tracer",
    "init_observability",
    "register_collection_size_reader",
    "shutdown_observability",
]
