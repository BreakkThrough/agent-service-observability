"""Central attribute and metric name constants.

Keeping every telemetry key here avoids magic strings and makes renames
safe across spans, metrics, and logs. Metric *labels* intentionally use
only bounded cardinalities (see MetricLabel).
"""

from __future__ import annotations

from enum import StrEnum


class SpanAttr(StrEnum):
    """Span / log attribute keys (unbounded values are OK on spans/logs)."""

    TENANT_ID = "tenant.id"
    TASK_ID = "task.id"
    PRIORITY = "task.priority"
    STAGE = "pipeline.stage"
    TOOL_NAME = "tool.name"
    STATUS = "task.status"
    ERROR_TYPE = "error.type"
    PROMPT_LENGTH = "gen_ai.prompt.length"
    FAULT_BRANCH = "llm.fault_branch"
    HTTP_STATUS_CODE = "http.status_code"
    RETRY_ATTEMPT = "retry.attempt"
    RETRY_MAX = "retry.max_attempts"
    LLM_RETRY_PROMPT_TOKENS_ESTIMATE = "llm.retry_prompt_tokens_estimate"

    # OpenTelemetry GenAI semantic conventions
    GEN_AI_SYSTEM = "gen_ai.system"
    GEN_AI_REQUEST_MODEL = "gen_ai.request.model"
    GEN_AI_OPERATION_NAME = "gen_ai.operation.name"
    GEN_AI_USAGE_INPUT_TOKENS = "gen_ai.usage.input_tokens"
    GEN_AI_USAGE_OUTPUT_TOKENS = "gen_ai.usage.output_tokens"


class MetricName(StrEnum):
    """OTel instrument names — defined once, used everywhere."""

    TASK_REQUESTS = "task_requests_total"
    TASK_DURATION = "task_duration_seconds"
    TASK_QUEUE_WAIT = "task_queue_wait_seconds"
    QUEUE_WAIT_IN_FLIGHT = "queue_wait_in_flight"
    QUEUE_WAIT_REJECTED = "queue_wait_rejected_total"
    ACTIVE_TASKS = "active_tasks_in_flight"
    CACHE_HITS = "cache_hits_total"
    CACHE_MISSES = "cache_misses_total"
    LLM_CALL_DURATION = "llm_call_duration_seconds"
    LLM_CALLS = "llm_calls_total"
    LLM_RETRIES = "llm_retries_total"
    LLM_RETRY_TOKEN_ESTIMATE = "llm_retry_token_estimate_total"
    LLM_TOKENS = "llm_tokens_total"
    TOOL_DURATION = "tool_duration_seconds"
    TASK_RESULT_EMPTY = "task_result_empty_total"
    COLLECTION_SIZE = "collection_size"


class MetricLabel(StrEnum):
    """Bounded metric label keys only — never task_id / prompt / description."""

    TENANT_ID = "tenant_id"
    PRIORITY = "priority"
    STATUS = "status"
    STAGE = "stage"
    TOOL_NAME = "tool_name"
    STATUS_CODE = "status_code"
    TOKEN_TYPE = "token_type"
    CACHE_RESULT = "cache_result"
    COLLECTION = "collection"


class PipelineStage(StrEnum):
    """Known pipeline stages — keeps stage label cardinality bounded."""

    PLAN = "plan"
    TOOL_EXECUTION = "tool_execution"
    SUMMARIZE = "summarize"
    VALIDATION = "validation"
    QUEUE_WAIT = "queue_wait"


class GenAiValues:
    """Constant GenAI attribute values for this project."""

    SYSTEM = "mock_llm"
    MODEL = "mock-gpt-4"
    OPERATION_CHAT = "chat"
