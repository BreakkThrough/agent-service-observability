# Agent Service Observability

**Author:** [Manoj V — Senior Agentic AI Engineer at Trimble](https://mano-jv.github.io/)

An instrumented FastAPI agent-execution service with vendor-neutral traces,
metrics, and structured logs. Application code emits OpenTelemetry data to a
Collector; backend selection remains outside the application.

## Deliverables


| Document                                             | Description                                                                                                 |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `[DIAGNOSIS.md](DIAGNOSIS.md)`                       | **Primary deliverable** — 8 issues with telemetry evidence, root cause, discovery path, fixes, before/after |
| `[PRODUCTION_READINESS.md](PRODUCTION_READINESS.md)` | SLIs/SLOs, alerts, GCP/Kubernetes recommendations                                                           |
| `[OBSERVABILITY.md](OBSERVABILITY.md)`               | Architecture and design decisions (OTel, Collector, dual metric readers)                                    |
| `[evidence/](evidence/)`                             | Raw traces, Prometheus exports, load-test consoles, PNG charts                                              |
| `[docs/visualization.md](docs/visualization.md)`     | Prometheus/Jaeger configs and chart generation                                                              |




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



## Load tests



### Burst load (Phase 2/3)

```bash
python -m venv .venv
./.venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m tests.test_load
```

100 requests, concurrency 15, 3 tenants. Run three rounds for stable metrics.

### Sustained soak (Phase 4)

```bash
python -m tests.test_soak
```

Default: 900s (15 min) at 2.0 req/s, 70% traffic to `tenant-noisy`. Override:

```bash
SOAK_DURATION_SECONDS=300 SOAK_TARGET_RPS=2.0 python -m tests.test_soak
SOAK_RESULTS_JSON=evidence/sustained/10-supporting/load-tests/soak_results.json python -m tests.test_soak
```



## View traces, metrics, and logs



### Jaeger (traces)

1. Open [http://localhost:16686](http://localhost:16686)
2. Service: `agent-service`
3. Search by operation (`POST /tasks`, `llm_call`, `stage.summarize`) or tag (`task_id`, `tenant_id`)
4. Error traces: set *Tags* → `error=true`



### Prometheus (metrics)

1. Open [http://localhost:9090](http://localhost:9090)
2. Example queries — see `[docs/visualization.md](docs/visualization.md)`
3. Or scrape raw: `curl http://localhost:8080/metrics`



### Logs (correlated JSON)

```bash
docker compose logs agent-service
```

Each log line includes `trace_id`, `span_id`, `task_id`, and `event` when
inside a request. Filter failures:

```bash
docker compose logs agent-service 2>&1 | findstr task.failed
```



### Collect evidence for the report

```bash
pip install -r requirements-report.txt
python scripts/plot_metrics.py --out-dir evidence/before/10-supporting/prometheus
python scripts/collect_jaeger_evidence.py --out-dir evidence/before/10-supporting/jaeger
```

See `[docs/visualization.md](docs/visualization.md)` for sustained-profile and
post-fix chart commands.

## Configuration

The Compose file provides local defaults. Override these environment variables
for other environments:

**Core**

- `LLM_SERVER_URL` — inference endpoint; default `http://mock-llm:8081`
- `TASK_TIMEOUT_SECONDS` — pipeline deadline after semaphore; default `30`
- `MAX_CONCURRENT_TASKS` — global concurrent execution limit; default `5`
- `QUEUE_WAIT_TIMEOUT_SECONDS` — fail-fast 503 threshold; default `5`
- `TENANT_MAX_CONCURRENT` — per-tenant sub-cap; default `3`

**LLM / retries**

- `LLM_RATE_LIMIT_RPS` / `LLM_RATE_LIMIT_BURST` — client token bucket
- `RETRY_MAX_ATTEMPTS` — max LLM attempts; default `5`
- `RETRY_MAX_WALL_SECONDS` — retry wall-clock budget; default `8`
- `RETRY_BASE_DELAY` / `RETRY_BACKOFF_FACTOR` — exponential backoff

**Memory bounds (Phase 4)**

- `MAX_TASK_STORE_ENTRIES` — default `5000`
- `MAX_RESPONSE_CACHE_ENTRIES` — default `3000`
- `MAX_EXECUTION_LOG_ENTRIES` — default `3000`

**Observability**

- `SERVICE_NAME` / `SERVICE_VERSION` — OTel resource attributes
- `OTEL_EXPORTER_OTLP_ENDPOINT` — Collector OTLP gRPC endpoint
- `OTEL_EXPORTER_OTLP_INSECURE` — plaintext OTLP locally; default `true`

Leaving `OTEL_EXPORTER_OTLP_ENDPOINT` empty disables SDK initialization.

Collector config: `otel-collector-config.yaml`. Prometheus scrape: `prometheus.yml`.

## Verification

After submitting traffic:

```bash
curl http://localhost:8080/metrics
curl "http://localhost:16686/api/services"
docker compose logs agent-service
```

Expected evidence:

- task, queue, cache, LLM, token, retry, tool, and collection-size metrics
- distributed traces spanning agent-service and mock-llm
- stage and tool child spans with GenAI semantic attributes
- JSON logs correlated by `trace_id`, `span_id`, and `task_id`

See `OBSERVABILITY.md` for architecture and decision comparisons.

## AI Tool Usage



### Tools used


| Tool                                                           | Tasks                                                                                                                            |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **Cursor Agent**                                               | OTel instrumentation design, PromQL/Jaeger query drafting, diagnosis report structure, fix debate, code generation, doc drafting |
| **Reference repos** (`agentic-agent-svc`, `agentic-model-svc`) | Patterns for dual metric readers, cardinality discipline, Collector config                                                       |




### How I orchestrated it

Work proceeded in four phases, with AI proposing and me verifying against a
running system:

1. **Instrument** — AI drafted the `src/observability/` package; I reviewed
  cardinality rules and ran the stack to confirm `/metrics`, Jaeger, and log
   correlation worked.
2. **Diagnose** — AI suggested PromQL queries and Jaeger searches; I ran
  `tests.test_load`, exported raw JSON/charts into `evidence/before/`, and
   cross-checked every trace ID and metric value cited in `DIAGNOSIS.md`.
3. **Fix & verify** — AI proposed fixes per issue; I debated trade-offs (e.g.
  removing tenant lock vs. per-tenant cap), implemented, re-ran load tests, and
   captured `evidence/after/` before/after numbers.
4. **Sustained soak** — AI designed `tests.test_soak.py`; I ran a 15-minute
  skewed soak, confirmed issues only visible over time (memory growth, retry
   storms), implemented Phase 4 fixes, and re-verified.

**Division of labor:** AI accelerated boilerplate and hypothesis generation;
I owned running tests, collecting evidence, rejecting unproven claims, and
ensuring every number in the report maps to a file in `evidence/`.

### What worked well

- Phased prompts ("plan only", then "implement Phase 1") kept scope controlled.
- Pointing AI at my existing OTel repos produced production-grade patterns on
the first iteration (Collector routing, dual readers, bounded labels).
- Structured diagnosis template (evidence → root cause → discovery path → fix)
made the report auditable.
- Debating fixes before coding (tenant lock removal, async validation) avoided
over-engineering.



### What didn't work well

- AI initially flagged mock-LLM unreliability (10% 500, 5% 429) as a bug — had
to explicitly exclude it as intentional fault injection.
- Early "millions of users" recommendations conflated architectural limits
(multi-replica state) with observable bugs; required pushing back to
evidence-first sustained testing.
- PowerShell environment caused friction (`curl` aliased to `Invoke-WebRequest`);
AI suggestions assumed bash — I adapted commands manually.



### Incorrect AI results — how I caught them


| AI claim                                                     | How caught                                                                                                        | Resolution                                                                                    |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Summarize failure returns `COMPLETED` with empty result      | Code review spotted `is None` vs `text: ""`; organic load never hit it                                            | Engineered repro (`scripts/repro_swallowed_failure_*.py`); fixed condition; pytest regression |
| Per-tenant lock is the main latency source                   | Prom P95 queue wait ≈ P95 duration; Jaeger trace showed 28.6s in `queue_wait`                                     | Removed lock; verified 30s → 5s fail-fast in `evidence/after/`                                |
| Architectural gaps (Redis, async API) are "missed diagnosis" | Reasoned that single-instance load test cannot observe multi-replica failures                                     | Documented as production-readiness items in `PRODUCTION_READINESS.md`, not as runtime bugs    |
| All issues need fixing for scale                             | Sustained soak triage: sequential tools real but low impact (~300ms); memory growth real but bounded by FIFO caps | Fixed high-priority items only; deferred external store to prod doc                           |




## Pinned versions

Runtime: Python 3.12, FastAPI 0.115.0, OpenTelemetry 1.27.0 / 0.48b0.

Infrastructure: OTel Collector Contrib 0.111.0, Jaeger 1.57, Prometheus 2.54.1.

See `requirements.txt` and `docker-compose.yml` for authoritative pins.

## Stop the stack

```bash
docker compose down
```

