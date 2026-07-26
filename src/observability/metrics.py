"""Metrics setup — dual-reader MeterProvider + application instrument registry.

One set of OTel instruments; two readers:
  1. PeriodicExportingMetricReader → OTLP → Collector (production path)
  2. PrometheusMetricReader → scraped via GET /metrics (local PromQL evidence)

Cardinality rule: labels come only from MetricLabel (bounded sets).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from collections.abc import Callable
from typing import Any, Protocol, cast

from opentelemetry import metrics
from opentelemetry.metrics import Observation
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.metrics import Counter, Histogram, Meter, UpDownCounter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource

from src.observability.attributes import MetricName

logger = logging.getLogger(__name__)

_METER_NAME = "agent-platform"

# ponytail: module-level readers avoid circular imports; bounded to 3 collections.
_collection_size_readers: dict[str, Callable[[], int]] = {}


def register_collection_size_reader(collection: str, reader: Callable[[], int]) -> None:
    """Register a callback that returns len() for an in-memory collection."""
    _collection_size_readers[collection] = reader


def _observe_collection_sizes(_options: metrics.CallbackOptions) -> list[Observation]:
    from src.observability.attributes import MetricLabel

    observations: list[Observation] = []
    for name, reader in _collection_size_readers.items():
        try:
            observations.append(
                Observation(
                    reader(),
                    {MetricLabel.COLLECTION: name},
                )
            )
        except Exception:
            logger.debug("collection_size reader failed for %s", name, exc_info=True)
    return observations


class _Addable(Protocol):
    def add(self, amount: int | float, attributes: dict[str, Any] | None = None) -> None: ...


class _Recordable(Protocol):
    def record(self, amount: int | float, attributes: dict[str, Any] | None = None) -> None: ...


class _NoOpAdd:
    """Null Object — safe before OTel init; never allocates real instruments."""

    def add(self, amount: int | float, attributes: dict[str, Any] | None = None) -> None:
        return None


class _NoOpRecord:
    def record(self, amount: int | float, attributes: dict[str, Any] | None = None) -> None:
        return None


@dataclass(slots=True)
class MetricsRegistry:
    """Typed holder for all application instruments (Registry pattern)."""

    task_requests: Counter | _Addable
    task_duration: Histogram | _Recordable
    task_queue_wait: Histogram | _Recordable
    queue_wait_in_flight: UpDownCounter | _Addable
    queue_wait_rejected: Counter | _Addable
    active_tasks: UpDownCounter | _Addable
    cache_hits: Counter | _Addable
    cache_misses: Counter | _Addable
    llm_call_duration: Histogram | _Recordable
    llm_calls: Counter | _Addable
    llm_retries: Counter | _Addable
    llm_retry_token_estimate: Counter | _Addable
    llm_tokens: Counter | _Addable
    tool_duration: Histogram | _Recordable
    task_result_empty: Counter | _Addable
    collection_size: Any

    @classmethod
    def from_meter(cls, meter: Meter) -> MetricsRegistry:
        return cls(
            task_requests=meter.create_counter(
                MetricName.TASK_REQUESTS,
                description="Total task requests received",
                unit="1",
            ),
            task_duration=meter.create_histogram(
                MetricName.TASK_DURATION,
                description="End-to-end task handling duration",
                unit="s",
            ),
            task_queue_wait=meter.create_histogram(
                MetricName.TASK_QUEUE_WAIT,
                description="Time waiting for concurrency semaphore",
                unit="s",
            ),
            queue_wait_in_flight=meter.create_up_down_counter(
                MetricName.QUEUE_WAIT_IN_FLIGHT,
                description="Tasks currently waiting on the concurrency semaphore",
                unit="1",
            ),
            queue_wait_rejected=meter.create_counter(
                MetricName.QUEUE_WAIT_REJECTED,
                description="Tasks rejected after queue wait timeout (503)",
                unit="1",
            ),
            active_tasks=meter.create_up_down_counter(
                MetricName.ACTIVE_TASKS,
                description="Tasks currently executing (past queue wait)",
                unit="1",
            ),
            cache_hits=meter.create_counter(
                MetricName.CACHE_HITS,
                description="Response cache hits",
                unit="1",
            ),
            cache_misses=meter.create_counter(
                MetricName.CACHE_MISSES,
                description="Response cache misses",
                unit="1",
            ),
            llm_call_duration=meter.create_histogram(
                MetricName.LLM_CALL_DURATION,
                description="LLM call duration including retries",
                unit="s",
            ),
            llm_calls=meter.create_counter(
                MetricName.LLM_CALLS,
                description="LLM calls by outcome",
                unit="1",
            ),
            llm_retries=meter.create_counter(
                MetricName.LLM_RETRIES,
                description="LLM retry attempts",
                unit="1",
            ),
            llm_retry_token_estimate=meter.create_counter(
                MetricName.LLM_RETRY_TOKEN_ESTIMATE,
                description="Estimated prompt tokens consumed by failed retry attempts",
                unit="1",
            ),
            llm_tokens=meter.create_counter(
                MetricName.LLM_TOKENS,
                description="LLM tokens consumed",
                unit="1",
            ),
            tool_duration=meter.create_histogram(
                MetricName.TOOL_DURATION,
                description="Per-tool execution duration",
                unit="s",
            ),
            task_result_empty=meter.create_counter(
                MetricName.TASK_RESULT_EMPTY,
                description="Completed tasks that returned an empty result",
                unit="1",
            ),
            collection_size=meter.create_observable_gauge(
                MetricName.COLLECTION_SIZE,
                callbacks=[_observe_collection_sizes],
                description="In-memory collection entry counts",
                unit="1",
            ),
        )

    @classmethod
    def disabled(cls) -> MetricsRegistry:
        """Null Object used until / when OTel metrics are not configured."""
        add = _NoOpAdd()
        record = _NoOpRecord()
        return cls(
            task_requests=add,
            task_duration=record,
            task_queue_wait=record,
            queue_wait_in_flight=add,
            queue_wait_rejected=add,
            active_tasks=add,
            cache_hits=add,
            cache_misses=add,
            llm_call_duration=record,
            llm_calls=add,
            llm_retries=add,
            llm_retry_token_estimate=add,
            llm_tokens=add,
            tool_duration=record,
            task_result_empty=add,
            collection_size=None,
        )


_registry: MetricsRegistry = MetricsRegistry.disabled()


def get_metrics() -> MetricsRegistry:
    return _registry


def is_metrics_configured() -> bool:
    return isinstance(metrics.get_meter_provider(), MeterProvider)


def setup_metrics(
    *,
    resource: Resource,
    otlp_endpoint: str,
    insecure: bool,
) -> MeterProvider | None:
    """Configure dual-reader metrics once. Returns provider or None if already set."""
    global _registry

    if is_metrics_configured():
        logger.debug("MeterProvider already configured; skipping setup")
        return None

    otlp_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=otlp_endpoint, insecure=insecure),
    )
    prometheus_reader = PrometheusMetricReader()

    provider = MeterProvider(
        resource=resource,
        metric_readers=[otlp_reader, prometheus_reader],
    )
    metrics.set_meter_provider(provider)

    meter = metrics.get_meter(_METER_NAME)
    _registry = MetricsRegistry.from_meter(meter)

    try:
        from opentelemetry.instrumentation.system_metrics import (
            SystemMetricsInstrumentor,
        )

        # Lean config — avoid high-cardinality per-device disk/network labels
        SystemMetricsInstrumentor(
            config=cast(
                dict[str, list[str]],
                {
                "process.runtime.memory": ["rss", "vms"],
                "process.runtime.cpu.time": ["user", "system"],
                "process.runtime.gc_count": None,
                "process.runtime.thread_count": None,
                "process.runtime.cpu.utilization": None,
                "system.cpu.utilization": ["idle", "user", "system"],
                "system.memory.utilization": ["used", "free"],
                },
            )
        ).instrument()
    except Exception:
        # System metrics are best-effort; never block service startup.
        logger.warning("SystemMetricsInstrumentor failed to start", exc_info=True)

    logger.info("Metrics configured → OTLP %s + Prometheus /metrics", otlp_endpoint)
    return provider
