"""Application configuration.

All tunables come from environment variables with safe defaults so the
service can run locally without a full observability stack.
"""

import os


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


LLM_SERVER_URL = os.getenv("LLM_SERVER_URL", "http://mock-llm:8081")
TASK_TIMEOUT_SECONDS = int(os.getenv("TASK_TIMEOUT_SECONDS", "30"))
MAX_CONCURRENT_TASKS = int(os.getenv("MAX_CONCURRENT_TASKS", "5"))
QUEUE_WAIT_TIMEOUT_SECONDS = float(os.getenv("QUEUE_WAIT_TIMEOUT_SECONDS", "5"))
VALIDATION_MAX_CONCURRENCY = int(os.getenv("VALIDATION_MAX_CONCURRENCY", "3"))
VALIDATION_SHUTDOWN_GRACE_SECONDS = float(
    os.getenv("VALIDATION_SHUTDOWN_GRACE_SECONDS", "10"),
)

# LLM rate limiting
LLM_RATE_LIMIT_RPS = float(os.getenv("LLM_RATE_LIMIT_RPS", "10"))
LLM_RATE_LIMIT_BURST = int(os.getenv("LLM_RATE_LIMIT_BURST", "20"))

# Cost tracking
TOKEN_COST_PER_1K_INPUT = float(os.getenv("TOKEN_COST_PER_1K_INPUT", "0.003"))
TOKEN_COST_PER_1K_OUTPUT = float(os.getenv("TOKEN_COST_PER_1K_OUTPUT", "0.015"))

# Retry configuration
RETRY_MAX_ATTEMPTS = int(os.getenv("RETRY_MAX_ATTEMPTS", "5"))
RETRY_BASE_DELAY = float(os.getenv("RETRY_BASE_DELAY", "0.5"))
RETRY_BACKOFF_FACTOR = float(os.getenv("RETRY_BACKOFF_FACTOR", "2.0"))
RETRY_MAX_WALL_SECONDS = float(os.getenv("RETRY_MAX_WALL_SECONDS", "8.0"))

# In-memory collection bounds (ponytail: FIFO eviction; upgrade path = external store)
MAX_TASK_STORE_ENTRIES = int(os.getenv("MAX_TASK_STORE_ENTRIES", "5000"))
MAX_RESPONSE_CACHE_ENTRIES = int(os.getenv("MAX_RESPONSE_CACHE_ENTRIES", "3000"))
MAX_EXECUTION_LOG_ENTRIES = int(os.getenv("MAX_EXECUTION_LOG_ENTRIES", "3000"))

# Per-tenant concurrency cap — no tenant may hold more than this many global slots
TENANT_MAX_CONCURRENT = int(
    os.getenv("TENANT_MAX_CONCURRENT", str(max(1, MAX_CONCURRENT_TASKS * 2 // 3)))
)

# Observability — leave OTEL_EXPORTER_OTLP_ENDPOINT empty to disable the SDK
SERVICE_NAME = os.getenv("SERVICE_NAME", "agent-service")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "0.1.0")
OTEL_EXPORTER_OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
OTEL_EXPORTER_OTLP_INSECURE = _env_bool("OTEL_EXPORTER_OTLP_INSECURE", True)
