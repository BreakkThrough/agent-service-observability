"""Agent task orchestrator.

Coordinates the multi-step agent workflow:
  1. Plan — ask the LLM to create an execution plan
  2. Execute — run the required tools
  3. Summarise — ask the LLM to synthesise a final answer
  4. Validate — quality gate (async, non-blocking for the HTTP response)
"""

from __future__ import annotations

import logging
import time
import traceback
from typing import Any

from opentelemetry import context as otel_context
from opentelemetry.trace import Status, StatusCode

from src.background_tasks import run_with_validation_limit, track_background_task
from src.config import LLM_SERVER_URL, MAX_EXECUTION_LOG_ENTRIES
from src.llm_client import call_llm
from src.models import Priority, TaskResult, TaskStatus
from src.observability import (
    MetricLabel,
    PipelineStage,
    RequestContext,
    RequestContextSnapshot,
    SpanAttr,
    get_metrics,
    get_tracer,
    register_collection_size_reader,
)
from src.tool_executor import execute_tools

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)

# Execution audit trail for debugging and compliance review
_execution_log: list[dict] = []

register_collection_size_reader("execution_log", lambda: len(_execution_log))


def _append_execution_log(entry: dict) -> None:
    _execution_log.append(entry)
    while len(_execution_log) > MAX_EXECUTION_LOG_ENTRIES:
        _execution_log.pop(0)


async def run_task(
    task_id: str,
    description: str,
    tenant_id: str,
    priority: Priority,
) -> TaskResult:
    """Execute a full agent task through the plan-execute-summarise pipeline."""
    created = time.time()
    total_prompt_tokens = 0
    total_completion_tokens = 0
    metrics = get_metrics()

    try:
        # ── Step 1: Planning ──────────────────────────────────
        plan = await _stage_llm_call(
            stage=PipelineStage.PLAN,
            prompt=f"Plan the following task: {description}",
            max_tokens=256,
            task_id=task_id,
            tenant_id=tenant_id,
            priority=priority,
        )
        total_prompt_tokens += plan.get("prompt_tokens", 0)
        total_completion_tokens += plan.get("completion_tokens", 0)

        if plan.get("error"):
            return _failed(
                task_id, tenant_id, priority, plan["error"],
                total_prompt_tokens, total_completion_tokens, created,
            )

        # ── Step 2: Tool execution ───────────────────────────
        with tracer.start_as_current_span("stage.tool_execution") as span:
            span.set_attributes(
                {
                    SpanAttr.TASK_ID: task_id,
                    SpanAttr.TENANT_ID: tenant_id,
                    SpanAttr.STAGE: PipelineStage.TOOL_EXECUTION,
                }
            )
            with RequestContext.stage(PipelineStage.TOOL_EXECUTION):
                tools_to_run = [
                    ("search", {"query": description}),
                    ("database_lookup", {"key": tenant_id}),
                    ("calculator", {"expression": "1+1"}),
                ]
                logger.info(
                    "stage.tool_execution.start",
                    extra={"event": "stage.start", "tool_count": len(tools_to_run)},
                )
                tool_results = await execute_tools(tools_to_run)
                logger.info(
                    "stage.tool_execution.done",
                    extra={"event": "stage.done", "tool_count": len(tool_results)},
                )

        # ── Step 3: Summarise ────────────────────────────────
        summary_prompt = (
            f"Summarise results for task: {description}\n"
            f"Tool outputs: {tool_results}"
        )
        summary = await _stage_llm_call(
            stage=PipelineStage.SUMMARIZE,
            prompt=summary_prompt,
            max_tokens=512,
            task_id=task_id,
            tenant_id=tenant_id,
            priority=priority,
        )
        total_prompt_tokens += summary.get("prompt_tokens", 0)
        total_completion_tokens += summary.get("completion_tokens", 0)

        if summary.get("error") or not (summary.get("text") or "").strip():
            return _failed(
                task_id,
                tenant_id,
                priority,
                summary.get("error") or "Summarize produced no text",
                total_prompt_tokens,
                total_completion_tokens,
                created,
            )

        # ── Step 4: Quality validation (deferred) ────────────
        _schedule_validation(
            task_id=task_id,
            tenant_id=tenant_id,
            priority=priority,
            description=description,
            plan=plan,
            tool_results=tool_results,
            summary_prompt=summary_prompt,
            summary=summary,
            summary_text=summary.get("text", ""),
            prompt_tokens_so_far=total_prompt_tokens,
            completion_tokens_so_far=total_completion_tokens,
            created=created,
            parent_context=otel_context.get_current(),
            ctx_snapshot=RequestContext.get(),
        )

        metrics.llm_tokens.add(
            total_prompt_tokens,
            {
                MetricLabel.TENANT_ID: tenant_id,
                MetricLabel.TOKEN_TYPE: "input",
            },
        )
        metrics.llm_tokens.add(
            total_completion_tokens,
            {
                MetricLabel.TENANT_ID: tenant_id,
                MetricLabel.TOKEN_TYPE: "output",
            },
        )

        return TaskResult(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            tenant_id=tenant_id,
            priority=priority,
            result=summary.get("text", ""),
            token_usage={
                "prompt_tokens": total_prompt_tokens,
                "completion_tokens": total_completion_tokens,
            },
            created_at=created,
            completed_at=time.time(),
        )

    except Exception as e:
        # Provide detailed error context to help tenants
        # debug integration issues faster
        error_detail = (
            f"Task execution failed: {str(e)}\n"
            f"Trace: {traceback.format_exc()}\n"
            f"Pipeline stage: {'plan' if total_prompt_tokens == 0 else 'execute'}\n"
            f"LLM endpoint: {LLM_SERVER_URL}"
        )
        return _failed(
            task_id, tenant_id, priority, error_detail,
            total_prompt_tokens, total_completion_tokens, created,
        )


def _schedule_validation(
    *,
    task_id: str,
    tenant_id: str,
    priority: Priority,
    description: str,
    plan: dict[str, Any],
    tool_results: list,
    summary_prompt: str,
    summary: dict[str, Any],
    summary_text: str,
    prompt_tokens_so_far: int,
    completion_tokens_so_far: int,
    created: float,
    parent_context,
    ctx_snapshot: RequestContextSnapshot,
) -> None:
    async def _run() -> None:
        await run_with_validation_limit(
            _deferred_validation(
                task_id=task_id,
                tenant_id=tenant_id,
                priority=priority,
                description=description,
                plan=plan,
                tool_results=tool_results,
                summary_prompt=summary_prompt,
                summary=summary,
                summary_text=summary_text,
                prompt_tokens_so_far=prompt_tokens_so_far,
                completion_tokens_so_far=completion_tokens_so_far,
                created=created,
                parent_context=parent_context,
                ctx_snapshot=ctx_snapshot,
            )
        )

    track_background_task(_run())


async def _deferred_validation(
    *,
    task_id: str,
    tenant_id: str,
    priority: Priority,
    description: str,
    plan: dict[str, Any],
    tool_results: list,
    summary_prompt: str,
    summary: dict[str, Any],
    summary_text: str,
    prompt_tokens_so_far: int,
    completion_tokens_so_far: int,
    created: float,
    parent_context,
    ctx_snapshot: RequestContextSnapshot,
) -> None:
    token = otel_context.attach(parent_context)
    try:
        with RequestContext.bind(
            task_id=ctx_snapshot.task_id or task_id,
            tenant_id=ctx_snapshot.tenant_id or tenant_id,
            priority=ctx_snapshot.priority or priority.value,
        ):
            validation = await _stage_llm_call(
                stage=PipelineStage.VALIDATION,
                prompt=(
                    f"Rate the quality of this response (1-10) and flag "
                    f"any factual errors or compliance issues:\n\n"
                    f"{summary_text}"
                ),
                max_tokens=128,
                task_id=task_id,
                tenant_id=tenant_id,
                priority=priority,
            )
            metrics = get_metrics()
            val_in = int(validation.get("prompt_tokens", 0) or 0)
            val_out = int(validation.get("completion_tokens", 0) or 0)
            if val_in:
                metrics.llm_tokens.add(
                    val_in,
                    {
                        MetricLabel.TENANT_ID: tenant_id,
                        MetricLabel.TOKEN_TYPE: "input",
                    },
                )
            if val_out:
                metrics.llm_tokens.add(
                    val_out,
                    {
                        MetricLabel.TENANT_ID: tenant_id,
                        MetricLabel.TOKEN_TYPE: "output",
                    },
                )
            total_prompt = prompt_tokens_so_far + val_in
            total_completion = completion_tokens_so_far + val_out
            _append_execution_log(
                {
                    "task_id": task_id,
                    "tenant_id": tenant_id,
                    "description": description,
                    "plan_prompt": f"Plan the following task: {description}",
                    "plan_response": plan,
                    "tool_results": tool_results,
                    "summary_prompt": summary_prompt,
                    "summary_response": summary,
                    "quality_score": validation.get("text", ""),
                    "token_usage": {
                        "prompt": total_prompt,
                        "completion": total_completion,
                    },
                    "completed_at": time.time(),
                }
            )
    finally:
        otel_context.detach(token)


async def _stage_llm_call(
    *,
    stage: PipelineStage,
    prompt: str,
    max_tokens: int,
    task_id: str,
    tenant_id: str,
    priority: Priority,
) -> dict:
    """Run one LLM stage with a dedicated span and stage-scoped log context."""
    span_name = f"stage.{stage.value}"
    prompt_tokens_before = 0

    with tracer.start_as_current_span(span_name) as span:
        span.set_attributes(
            {
                SpanAttr.TASK_ID: task_id,
                SpanAttr.TENANT_ID: tenant_id,
                SpanAttr.PRIORITY: priority.value,
                SpanAttr.STAGE: stage.value,
            }
        )
        with RequestContext.stage(stage.value):
            logger.info(
                f"{span_name}.start",
                extra={
                    "event": "stage.start",
                    "prompt_length": len(prompt),
                },
            )
            result = await call_llm(
                prompt=prompt,
                max_tokens=max_tokens,
                stage=stage.value,
            )
            in_tokens = int(result.get("prompt_tokens", 0) or 0)
            out_tokens = int(result.get("completion_tokens", 0) or 0)
            span.set_attribute(SpanAttr.GEN_AI_USAGE_INPUT_TOKENS, in_tokens)
            span.set_attribute(SpanAttr.GEN_AI_USAGE_OUTPUT_TOKENS, out_tokens)

            if result.get("error"):
                span.set_status(Status(StatusCode.ERROR, str(result["error"])))
                logger.warning(
                    f"{span_name}.failed",
                    extra={
                        "event": "stage.failed",
                        "error": str(result["error"])[:500],
                        "prompt_tokens": in_tokens,
                        "completion_tokens": out_tokens,
                    },
                )
            else:
                logger.info(
                    f"{span_name}.done",
                    extra={
                        "event": "stage.done",
                        "prompt_tokens": in_tokens,
                        "completion_tokens": out_tokens,
                        "token_delta": in_tokens + out_tokens - prompt_tokens_before,
                    },
                )
            return result


def _failed(
    task_id: str,
    tenant_id: str,
    priority: Priority,
    error: str,
    prompt_tokens: int,
    completion_tokens: int,
    created: float,
) -> TaskResult:
    return TaskResult(
        task_id=task_id,
        status=TaskStatus.FAILED,
        tenant_id=tenant_id,
        priority=priority,
        error=error,
        token_usage={
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        },
        created_at=created,
        completed_at=time.time(),
    )
