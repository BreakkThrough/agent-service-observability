# Agent Service Observability

An instrumented FastAPI agent-execution service with vendor-neutral traces,
metrics, and structured logs. Application code emits OpenTelemetry data to a
Collector; backend selection remains outside the application.

## Prerequisites

- Docker Desktop with Docker Compose v2
- Python 3.12 for running tests locally
- Ports `8080`, `8081`, `4317`, `4318`, `9090`, and `16686` available

## Start the complete stack

```bash
docker compose up --build -d
docker compose ps
```

Open:

- Agent API: `http://localhost:8080`
- Agent health: `http://localhost:8080/health`
- Prometheus metrics: `http://localhost:8080/metrics`
- Prometheus UI: `http://localhost:9090`
- Jaeger UI: `http://localhost:16686`
- Mock LLM health: `http://localhost:8081/health`

Submit a task:

```bash
curl -X POST http://localhost:8080/tasks \
  -H "Content-Type: application/json" \
  -d '{"task_description":"Summarise the quarterly report","tenant_id":"tenant-alpha","priority":"normal"}'
```

Run the load test from the project root:

```bash
python -m venv .venv
./.venv/Scripts/activate
pip install -r requirements.txt
python -m tests.test_load
```

On Linux or macOS, activate the environment with:

```bash
source .venv/bin/activate
```

Stop the stack:

```bash
docker compose down
```

## Configuration

The Compose file provides local defaults. Override these environment variables
for other environments:

- `LLM_SERVER_URL` — inference endpoint; default `http://mock-llm:8081`
- `TASK_TIMEOUT_SECONDS` — task deadline; default `30`
- `MAX_CONCURRENT_TASKS` — concurrent execution limit; default `5`
- `LLM_RATE_LIMIT_RPS` — sustained downstream request rate; default `10`
- `LLM_RATE_LIMIT_BURST` — rate limiter burst capacity; default `20`
- `RETRY_MAX_ATTEMPTS` — maximum LLM attempts; default `5`
- `RETRY_BASE_DELAY` — initial retry delay in seconds; default `0.5`
- `RETRY_BACKOFF_FACTOR` — retry delay multiplier; default `2.0`
- `SERVICE_NAME` — OpenTelemetry service identity
- `SERVICE_VERSION` — service version attached to telemetry; default `0.1.0`
- `OTEL_EXPORTER_OTLP_ENDPOINT` — Collector OTLP gRPC endpoint
- `OTEL_EXPORTER_OTLP_INSECURE` — use plaintext OTLP locally; default `true`

Leaving `OTEL_EXPORTER_OTLP_ENDPOINT` empty disables SDK initialization, so the
application can run without the observability stack.

The Collector configuration is in `otel-collector-config.yaml`. Configure a
different telemetry backend by adding its exporter there and referencing it
from the trace, metric, or log pipeline. Keep credentials in environment
variables or a secret manager, never in configuration files.

Prometheus scrape settings are in `prometheus.yml`.

## Pinned versions

Runtime:

- Python image: `python:3.12-slim`
- FastAPI: `0.115.0`
- Uvicorn: `0.30.0`
- HTTPX: `0.27.0`
- Pydantic: `2.9.0`
- OpenTelemetry API and SDK: `1.27.0`
- OpenTelemetry instrumentations/exporter compatibility line: `0.48b0`
- Prometheus client: `0.21.0`

Infrastructure:

- OpenTelemetry Collector Contrib: `0.111.0`
- Jaeger all-in-one: `1.57`
- Prometheus: `2.54.1`

Python package pins are authoritative in `requirements.txt`; container pins are
authoritative in `docker-compose.yml`.

## Verification

After submitting traffic:

```bash
curl http://localhost:8080/metrics
curl "http://localhost:16686/api/services"
docker compose logs agent-service
docker compose logs otel-collector
```

Expected evidence:

- task, queue, cache, LLM, token, retry, and tool metrics
- one distributed trace spanning both services
- stage and tool child spans with GenAI semantic attributes
- JSON logs correlated by `trace_id`, `span_id`, and `task_id`
- clean provider shutdown without unflushed-exporter warnings

See `OBSERVABILITY.md` for the architecture and decision comparisons.
