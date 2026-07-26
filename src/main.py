"""FastAPI application — Agent Execution Service.

Provides the HTTP API for submitting and querying agent tasks.
Observability is wired via lifespan (init on startup, flush on shutdown).
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from pydantic import BaseModel, Field

from src.background_tasks import shutdown_background_tasks
from src.config import (
    MAX_CONCURRENT_TASKS,
    MAX_RESPONSE_CACHE_ENTRIES,
    MAX_TASK_STORE_ENTRIES,
    QUEUE_WAIT_TIMEOUT_SECONDS,
    TASK_TIMEOUT_SECONDS,
    TENANT_MAX_CONCURRENT,
)
from src.models import Priority, TaskResult, TaskStatus
from src.observability import (
    MetricLabel,
    PipelineStage,
    RequestContext,
    SpanAttr,
    get_metrics,
    get_tracer,
    init_observability,
    register_collection_size_reader,
    shutdown_observability,
)
from src.orchestrator import run_task

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)

CAPACITY_ERROR = "Service at capacity, retry later"

# Task storage
task_store: dict[str, TaskResult] = {}

# Response cache for repeated queries — avoids redundant LLM calls
_response_cache: dict[str, dict] = {}

# Limit concurrent task executions to protect downstream LLM service
_task_semaphore = asyncio.Semaphore(MAX_CONCURRENT_TASKS)
_tenant_semaphores: dict[str, asyncio.Semaphore] = {}


def _tenant_semaphore(tenant_id: str) -> asyncio.Semaphore:
    sem = _tenant_semaphores.get(tenant_id)
    if sem is None:
        sem = asyncio.Semaphore(TENANT_MAX_CONCURRENT)
        _tenant_semaphores[tenant_id] = sem
    return sem


def _evict_oldest(store: dict, max_entries: int) -> None:
    while len(store) > max_entries:
        store.pop(next(iter(store)))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Providers + FastAPI instrumentation are wired at import time
    # (middleware cannot be added after the app has started).
    yield
    await shutdown_background_tasks()
    shutdown_observability()


app = FastAPI(title="Agent Execution Service", lifespan=lifespan)

# Wire OTel before uvicorn freezes the middleware stack
init_observability(app)

register_collection_size_reader("task_store", lambda: len(task_store))
register_collection_size_reader("response_cache", lambda: len(_response_cache))


class CreateTaskBody(BaseModel):
    task_description: str = Field(..., min_length=1, max_length=8_000)
    tenant_id: str = Field(..., min_length=1, max_length=128)
    priority: Priority = Priority.NORMAL


class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    tenant_id: str
    priority: Priority
    result: Optional[str] = None
    error: Optional[str] = None
    token_usage: Optional[dict] = None
    created_at: Optional[float] = None
    completed_at: Optional[float] = None


def _bounded_labels(*, tenant_id: str, priority: Priority, status: str) -> dict[str, str]:
    """Metric labels — only bounded sets (cardinality discipline)."""
    return {
        MetricLabel.TENANT_ID: tenant_id,
        MetricLabel.PRIORITY: priority.value,
        MetricLabel.STATUS: status,
    }


@app.post("/tasks", response_model=TaskResponse)
async def create_task(body: CreateTaskBody):
    task_id = str(uuid.uuid4())
    metrics = get_metrics()
    started = time.perf_counter()
    span = trace.get_current_span()
    span.set_attributes(
        {
            SpanAttr.TASK_ID: task_id,
            SpanAttr.TENANT_ID: body.tenant_id,
            SpanAttr.PRIORITY: body.priority.value,
        }
    )

    with RequestContext.bind(
        task_id=task_id,
        tenant_id=body.tenant_id,
        priority=body.priority.value,
    ):
        logger.info(
            "task.received",
            extra={
                "event": "task.received",
                "description_length": len(body.task_description),
            },
        )

        # Cache key: tenant + description (priority excluded because
        # task results are priority-independent in the current design)
        cache_key = f"{body.tenant_id}:{body.task_description}"
        if cache_key in _response_cache:
            cached = _response_cache[cache_key]
            result = TaskResult(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                tenant_id=body.tenant_id,
                priority=body.priority,
                result=cached.get("result"),
                token_usage={"prompt_tokens": 0, "completion_tokens": 0},
                created_at=time.time(),
                completed_at=time.time(),
            )
            task_store[task_id] = result
            _evict_oldest(task_store, MAX_TASK_STORE_ENTRIES)
            metrics.cache_hits.add(
                1,
                {
                    MetricLabel.TENANT_ID: body.tenant_id,
                    MetricLabel.PRIORITY: body.priority.value,
                },
            )
            _record_task_outcome(result, started, cache_hit=True)
            return _to_response(result)

        metrics.cache_misses.add(
            1,
            {
                MetricLabel.TENANT_ID: body.tenant_id,
                MetricLabel.PRIORITY: body.priority.value,
            },
        )

        task_store[task_id] = TaskResult(
            task_id=task_id,
            status=TaskStatus.PENDING,
            tenant_id=body.tenant_id,
            priority=body.priority,
        )
        _evict_oldest(task_store, MAX_TASK_STORE_ENTRIES)

        result = await _guarded_execute(task_id, body)

        task_store[task_id] = result
        _evict_oldest(task_store, MAX_TASK_STORE_ENTRIES)

        if result.status == TaskStatus.COMPLETED:
            _response_cache[cache_key] = {"result": result.result}
            _evict_oldest(_response_cache, MAX_RESPONSE_CACHE_ENTRIES)

        _record_task_outcome(result, started, cache_hit=False)

        if result.error == CAPACITY_ERROR:
            span.set_status(Status(StatusCode.ERROR, CAPACITY_ERROR))
            return JSONResponse(
                status_code=503,
                content=_to_response(result).model_dump(),
                headers={"Retry-After": str(int(QUEUE_WAIT_TIMEOUT_SECONDS))},
            )

        return _to_response(result)


async def _guarded_execute(task_id: str, body: CreateTaskBody) -> TaskResult:
    """Acquire concurrency semaphore, then run the pipeline.

    ``queue_wait`` and ``run_task`` are sibling spans under the FastAPI root
    span — wait must end before execution starts for accurate timings.
    """
    metrics = get_metrics()
    queue_labels: dict[str, str] = {
        MetricLabel.TENANT_ID: body.tenant_id,
        MetricLabel.PRIORITY: body.priority.value,
    }

    wait_started = time.perf_counter()
    depth_held = True
    metrics.queue_wait_in_flight.add(1, queue_labels)

    sem_acquired = False
    tenant_sem = _tenant_semaphore(body.tenant_id)
    tenant_held = False
    try:
        with tracer.start_as_current_span("queue_wait") as wait_span:
            wait_span.set_attributes(
                {
                    SpanAttr.TASK_ID: task_id,
                    SpanAttr.TENANT_ID: body.tenant_id,
                    SpanAttr.PRIORITY: body.priority.value,
                    SpanAttr.STAGE: PipelineStage.QUEUE_WAIT,
                }
            )
            with RequestContext.stage(PipelineStage.QUEUE_WAIT):
                try:
                    await asyncio.wait_for(
                        tenant_sem.acquire(),
                        timeout=QUEUE_WAIT_TIMEOUT_SECONDS,
                    )
                    tenant_held = True
                    await asyncio.wait_for(
                        _task_semaphore.acquire(),
                        timeout=QUEUE_WAIT_TIMEOUT_SECONDS,
                    )
                except asyncio.TimeoutError:
                    metrics.queue_wait_rejected.add(1, queue_labels)
                    wait_span.set_status(Status(StatusCode.ERROR, CAPACITY_ERROR))
                    return TaskResult(
                        task_id=task_id,
                        status=TaskStatus.FAILED,
                        tenant_id=body.tenant_id,
                        priority=body.priority,
                        error=CAPACITY_ERROR,
                        token_usage={"prompt_tokens": 0, "completion_tokens": 0},
                        created_at=time.time(),
                        completed_at=time.time(),
                    )
                sem_acquired = True

                wait_seconds = time.perf_counter() - wait_started
                metrics.task_queue_wait.record(wait_seconds, queue_labels)
                wait_span.set_attribute("queue.wait_seconds", wait_seconds)

        metrics.queue_wait_in_flight.add(-1, queue_labels)
        depth_held = False

        metrics.active_tasks.add(1, queue_labels)
        try:
            with tracer.start_as_current_span("run_task") as run_span:
                run_span.set_attributes(
                    {
                        SpanAttr.TASK_ID: task_id,
                        SpanAttr.TENANT_ID: body.tenant_id,
                        SpanAttr.PRIORITY: body.priority.value,
                    }
                )
                try:
                    return await asyncio.wait_for(
                        run_task(
                            task_id=task_id,
                            description=body.task_description,
                            tenant_id=body.tenant_id,
                            priority=body.priority,
                        ),
                        timeout=TASK_TIMEOUT_SECONDS,
                    )
                except asyncio.TimeoutError:
                    run_span.set_status(
                        Status(StatusCode.ERROR, "Task execution exceeded time limit"),
                    )
                    return TaskResult(
                        task_id=task_id,
                        status=TaskStatus.FAILED,
                        tenant_id=body.tenant_id,
                        priority=body.priority,
                        error="Task execution exceeded time limit",
                        token_usage={"prompt_tokens": 0, "completion_tokens": 0},
                        created_at=time.time(),
                        completed_at=time.time(),
                    )
        finally:
            metrics.active_tasks.add(-1, queue_labels)
    finally:
        if depth_held:
            metrics.queue_wait_in_flight.add(-1, queue_labels)
        if sem_acquired:
            _task_semaphore.release()
        if tenant_held:
            tenant_sem.release()


def _record_task_outcome(
    result: TaskResult,
    started: float,
    *,
    cache_hit: bool,
) -> None:
    metrics = get_metrics()
    duration = time.perf_counter() - started
    labels = _bounded_labels(
        tenant_id=result.tenant_id,
        priority=result.priority,
        status=result.status.value,
    )
    metrics.task_requests.add(1, labels)
    metrics.task_duration.record(duration, labels)

    if (
        result.status == TaskStatus.COMPLETED
        and not (result.result and result.result.strip())
    ):
        metrics.task_result_empty.add(
            1,
            {
                MetricLabel.TENANT_ID: result.tenant_id,
                MetricLabel.PRIORITY: result.priority.value,
            },
        )

    event = "task.completed" if result.status == TaskStatus.COMPLETED else "task.failed"
    logger.info(
        event,
        extra={
            "event": event,
            "status": result.status.value,
            "duration_seconds": round(duration, 4),
            "cache_hit": cache_hit,
            "has_result": bool(result.result),
            "error_type": type(result.error).__name__ if result.error else "",
        },
    )


@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    if task_id not in task_store:
        raise HTTPException(status_code=404, detail="Task not found")
    return _to_response(task_store[task_id])


@app.get("/health")
async def health():
    return {"status": "ok"}


def _to_response(r: TaskResult) -> TaskResponse:
    return TaskResponse(
        task_id=r.task_id,
        status=r.status,
        tenant_id=r.tenant_id,
        priority=r.priority,
        result=r.result,
        error=r.error,
        token_usage=r.token_usage,
        created_at=r.created_at,
        completed_at=r.completed_at,
    )
