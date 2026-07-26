"""LLM inference client.

Handles communication with the LLM inference server,
including retry logic with exponential backoff.

Telemetry: one span per logical call (GenAI semconv), retry events on
transient failures, and bounded-label metrics. Raw prompts are never
attached as metric labels.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time

import httpx
from opentelemetry.trace import Status, StatusCode

from src.config import (
    LLM_RATE_LIMIT_BURST,
    LLM_RATE_LIMIT_RPS,
    LLM_SERVER_URL,
    RETRY_BACKOFF_FACTOR,
    RETRY_BASE_DELAY,
    RETRY_MAX_ATTEMPTS,
    RETRY_MAX_WALL_SECONDS,
    TASK_TIMEOUT_SECONDS,
)
from src.observability import (
    GenAiValues,
    MetricLabel,
    RequestContext,
    SpanAttr,
    get_metrics,
    get_tracer,
)

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)

# Shared HTTP client (connection pooling)
_http_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    """Get or create the shared HTTP client."""
    global _http_client
    if _http_client is None:
        _http_client = httpx.AsyncClient(
            timeout=TASK_TIMEOUT_SECONDS,
            limits=httpx.Limits(
                max_connections=50,
                max_keepalive_connections=20,
            ),
        )
        # Prefer client-level instrumentation when global instrumentor
        # was not activated (e.g. OTel disabled at startup).
        try:
            from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

            HTTPXClientInstrumentor.instrument_client(_http_client)
        except Exception:
            logger.debug("httpx client instrumentation skipped", exc_info=True)
    return _http_client


class _TokenBucket:
    """Rate limiter to protect the downstream LLM service from overload
    and prevent runaway inference costs during traffic spikes."""

    def __init__(self, rate: float, capacity: int):
        self._rate = rate
        self._capacity = capacity
        self._tokens = float(capacity)
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_refill
            self._tokens = min(
                self._capacity,
                self._tokens + elapsed * self._rate,
            )
            self._last_refill = now
            while self._tokens < 1:
                wait = (1 - self._tokens) / self._rate
                await asyncio.sleep(wait)
                now = time.monotonic()
                elapsed = now - self._last_refill
                self._tokens = min(
                    self._capacity,
                    self._tokens + elapsed * self._rate,
                )
                self._last_refill = now
            self._tokens -= 1


_rate_limiter = _TokenBucket(rate=LLM_RATE_LIMIT_RPS, capacity=LLM_RATE_LIMIT_BURST)


def success_token_accounting(
    data: dict,
    accumulated_tokens: int,
) -> tuple[int, int]:
    """Return provider prompt tokens and separate retry estimate.

    Failed retry attempts are tracked as an estimate only — never folded
    into the billed prompt token count from the successful response.
    """
    prompt_tokens = int(data.get("prompt_tokens", 0) or 0)
    retry_estimate = accumulated_tokens if accumulated_tokens > 0 else 0
    return prompt_tokens, retry_estimate


async def call_llm(
    prompt: str,
    max_tokens: int = 512,
    stage: str = "unknown",
) -> dict:
    """Call the LLM inference endpoint with retry and exponential backoff.

    Returns a dict with keys: text, prompt_tokens, completion_tokens.
    On failure after all retries, returns dict with 'error' key.
    """
    metrics = get_metrics()
    client = _get_client()
    last_error: str | None = None
    last_status: int | None = None
    accumulated_tokens = 0
    started = time.perf_counter()
    ctx = RequestContext.get()

    with tracer.start_as_current_span("llm_call") as span:
        span.set_attributes(
            {
                SpanAttr.GEN_AI_SYSTEM: GenAiValues.SYSTEM,
                SpanAttr.GEN_AI_REQUEST_MODEL: GenAiValues.MODEL,
                SpanAttr.GEN_AI_OPERATION_NAME: GenAiValues.OPERATION_CHAT,
                SpanAttr.STAGE: stage,
                SpanAttr.PROMPT_LENGTH: len(prompt),
                SpanAttr.RETRY_MAX: RETRY_MAX_ATTEMPTS,
            }
        )
        if ctx.task_id:
            span.set_attribute(SpanAttr.TASK_ID, ctx.task_id)
        if ctx.tenant_id:
            span.set_attribute(SpanAttr.TENANT_ID, ctx.tenant_id)

        retry_deadline = time.perf_counter() + RETRY_MAX_WALL_SECONDS

        for attempt in range(RETRY_MAX_ATTEMPTS):
            if time.perf_counter() >= retry_deadline:
                last_error = last_error or "LLM retry wall-clock budget exceeded"
                break
            try:
                await _rate_limiter.acquire()
                response = await client.post(
                    f"{LLM_SERVER_URL}/v1/inference",
                    json={"prompt": prompt, "max_tokens": max_tokens},
                )

                if response.status_code == 200:
                    data = response.json()
                    in_tok, retry_estimate = success_token_accounting(
                        data, accumulated_tokens,
                    )
                    out_tok = int(data.get("completion_tokens", 0) or 0)
                    span.set_attribute(SpanAttr.GEN_AI_USAGE_INPUT_TOKENS, in_tok)
                    span.set_attribute(SpanAttr.GEN_AI_USAGE_OUTPUT_TOKENS, out_tok)
                    if retry_estimate > 0:
                        span.set_attribute(
                            SpanAttr.LLM_RETRY_PROMPT_TOKENS_ESTIMATE,
                            retry_estimate,
                        )
                        metrics.llm_retry_token_estimate.add(
                            retry_estimate,
                            {MetricLabel.STAGE: stage},
                        )
                    data["prompt_tokens"] = in_tok
                    _record_llm_success(metrics, stage, started, last_status=200)
                    return data

                last_status = response.status_code
                last_error = f"LLM returned {response.status_code}"

                if response.status_code == 500:
                    accumulated_tokens += max(1, len(prompt.split()))

                span.add_event(
                    "retry_attempt",
                    {
                        SpanAttr.RETRY_ATTEMPT: attempt + 1,
                        SpanAttr.HTTP_STATUS_CODE: response.status_code,
                        SpanAttr.ERROR_TYPE: last_error,
                    },
                )
                metrics.llm_retries.add(
                    1,
                    {
                        MetricLabel.STAGE: stage,
                        MetricLabel.STATUS_CODE: str(response.status_code),
                    },
                )

            except httpx.TimeoutException:
                last_error = "LLM request timed out"
                last_status = 408
                span.add_event(
                    "retry_attempt",
                    {
                        SpanAttr.RETRY_ATTEMPT: attempt + 1,
                        SpanAttr.HTTP_STATUS_CODE: 408,
                        SpanAttr.ERROR_TYPE: "timeout",
                    },
                )
                metrics.llm_retries.add(
                    1,
                    {
                        MetricLabel.STAGE: stage,
                        MetricLabel.STATUS_CODE: "408",
                    },
                )
            except Exception as e:
                last_error = str(e)
                last_status = 0
                span.add_event(
                    "retry_attempt",
                    {
                        SpanAttr.RETRY_ATTEMPT: attempt + 1,
                        SpanAttr.HTTP_STATUS_CODE: 0,
                        SpanAttr.ERROR_TYPE: type(e).__name__,
                    },
                )
                metrics.llm_retries.add(
                    1,
                    {
                        MetricLabel.STAGE: stage,
                        MetricLabel.STATUS_CODE: "0",
                    },
                )

            if attempt < RETRY_MAX_ATTEMPTS - 1:
                delay = RETRY_BASE_DELAY * (RETRY_BACKOFF_FACTOR ** attempt)
                jitter = random.uniform(0, delay * 0.3)
                sleep_for = delay + jitter
                remaining = retry_deadline - time.perf_counter()
                if remaining <= 0:
                    last_error = last_error or "LLM retry wall-clock budget exceeded"
                    break
                await asyncio.sleep(min(sleep_for, remaining))

        # Final failure only — do not mark ERROR on intermediate retries
        span.set_status(Status(StatusCode.ERROR, last_error or "llm_failed"))
        if last_status is not None:
            span.set_attribute(SpanAttr.HTTP_STATUS_CODE, last_status)
        _record_llm_failure(metrics, stage, started, last_status)
        logger.warning(
            "llm_call.exhausted",
            extra={
                "event": "llm_call.exhausted",
                "stage": stage,
                "status_code": last_status,
                "error": (last_error or "")[:500],
                "attempts": RETRY_MAX_ATTEMPTS,
            },
        )
        return {
            "error": last_error,
            "text": "",
            "prompt_tokens": accumulated_tokens,
            "completion_tokens": 0,
            "status_code": last_status,
        }


def _record_llm_success(metrics, stage: str, started: float, *, last_status: int) -> None:
    labels = {
        MetricLabel.STAGE: stage,
        MetricLabel.STATUS_CODE: str(last_status),
    }
    metrics.llm_calls.add(1, labels)
    metrics.llm_call_duration.record(time.perf_counter() - started, labels)


def _record_llm_failure(metrics, stage: str, started: float, last_status: int | None) -> None:
    labels = {
        MetricLabel.STAGE: stage,
        MetricLabel.STATUS_CODE: str(last_status if last_status is not None else 0),
    }
    metrics.llm_calls.add(1, labels)
    metrics.llm_call_duration.record(time.perf_counter() - started, labels)
