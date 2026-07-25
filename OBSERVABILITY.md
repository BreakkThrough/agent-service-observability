# Observability Architecture

## Goals

- Correlate a task across API handling, queue wait, orchestration, tools, LLM
  retries, and the mock inference service.
- Keep application instrumentation independent of any telemetry vendor.
- Expose bounded-cardinality operational metrics suitable for alerting.
- Preserve telemetry during normal process shutdown.
- Avoid collecting prompts, tool arguments, or other sensitive payloads.

## Final architecture

```mermaid
flowchart LR
    Client -->|POST /tasks| Agent[Agent service]
    Agent -->|HTTP + trace context| LLM[Mock LLM]
    Agent -->|OTLP gRPC| Collector[OpenTelemetry Collector]
    LLM -->|OTLP gRPC| Collector
    Collector -->|OTLP| Jaeger
    Collector -->|debug or configured exporter| SignalBackend[Metric and log backend]
    Prometheus -->|scrape /metrics| Agent
    Agent -->|JSON stdout| ContainerLogs[Container logs]
```

Application modules use OpenTelemetry APIs and standard logging. SDK provider
construction and exporter configuration are isolated under
`src/observability/`. The Collector is the boundary where deployment-specific
backend choices are made.

## Signal flow

### Traces

- FastAPI instrumentation creates server spans.
- HTTPX instrumentation creates client spans and propagates `traceparent`.
- Explicit spans model `queue_wait`, `run_task`, pipeline stages, LLM calls,
  retries, and tools.
- GenAI spans use standard `gen_ai.*` attributes.
- Batched spans travel through OTLP gRPC to the Collector and then Jaeger.

### Metrics

One `MeterProvider` owns every instrument and has two readers:

1. `PeriodicExportingMetricReader` pushes OTLP metrics to the Collector.
2. `PrometheusMetricReader` exposes the same instruments at `/metrics`.

No parallel raw Prometheus counters exist. This prevents two metric definitions
from drifting apart.

Metric dimensions are limited to bounded values such as tenant, priority,
status, stage, tool name, token type, and response status. Task identifiers,
descriptions, prompts, and other request-specific values are excluded.

### Logs

- Standard library logging remains the application interface.
- A JSON stdout handler supports local operations and container log collection.
- An OpenTelemetry logging handler exports the same records through OTLP.
- A `contextvars` request context enriches records without leaking values
  between concurrent asynchronous requests.
- Active trace and span identifiers correlate logs with distributed traces.

## Component responsibilities

- `attributes.py` owns telemetry names and bounded enum values.
- `context.py` owns request-scoped log correlation.
- `tracing.py` configures trace providers and framework instrumentation.
- `metrics.py` configures readers and exposes a typed metric registry.
- `logging_setup.py` configures structured stdout and OTLP handlers.
- `init.py` is the facade for idempotent initialization and graceful shutdown.
- `otel-collector-config.yaml` owns routing, batching, resource enrichment, and
  backend exporters.
- `prometheus.yml` owns pull-based scrape configuration.

## Decision comparisons

### OpenTelemetry API versus a vendor SDK

Chosen: OpenTelemetry.

- A vendor SDK can provide faster proprietary integration but couples
  application code, attributes, and deployment to one backend.
- OpenTelemetry provides standard APIs and semantic conventions while allowing
  backend replacement in Collector configuration.
- This keeps business code stable when deployment requirements change.

### Collector routing versus direct application exporters

Chosen: Collector routing.

- Direct exporters reduce one infrastructure component but duplicate endpoint,
  retry, authentication, and routing logic across services.
- The Collector centralizes batching, memory limits, enrichment, fan-out, and
  credentials.
- Applications only need one OTLP endpoint.

### OTLP gRPC versus OTLP HTTP

Chosen: OTLP gRPC for application export.

- Both protocols are interoperable.
- gRPC provides an efficient long-lived binary transport for all three signals.
- The Collector still listens on both `4317` and `4318`, preserving deployment
  flexibility.

### Dual metric readers versus separate metric implementations

Chosen: one provider with OTLP and Prometheus readers.

- Separate OpenTelemetry and Prometheus counters would duplicate definitions,
  labels, and recording calls.
- Dual readers export the same instruments to both destinations.
- This reduces maintenance cost and eliminates divergent metric semantics.

### Automatic instrumentation versus manual instrumentation

Chosen: a hybrid.

- Automatic FastAPI and HTTPX instrumentation supplies protocol spans and
  context propagation with little code.
- Explicit business spans describe queueing, orchestration stages, LLM retries,
  token use, and tools.
- Automatic instrumentation alone lacks domain meaning; manual-only
  instrumentation risks incomplete protocol propagation.

### Batch processors versus synchronous export

Chosen: batch processors.

- Synchronous export increases request latency and makes backend availability
  part of the request path.
- Batching amortizes transport overhead and isolates request handling.
- Lifespan shutdown explicitly flushes providers to reduce telemetry loss.

### `contextvars` versus passing correlation fields through every function

Chosen: `contextvars`.

- Explicit parameters are visible but pollute business interfaces and are easy
  to omit in deeper calls.
- Global mutable state is unsafe under asynchronous concurrency.
- `contextvars` provides task-local propagation with explicit bind/reset
  boundaries.

### Request payload capture versus metadata-only telemetry

Chosen: metadata only.

- Payload capture can speed debugging but creates privacy, security, retention,
  and cost risks.
- Prompts and tool arguments are not emitted. Lengths and argument-key names
  provide operational context without exposing content.

## Reliability and security constraints

- Initialization is conditional and idempotent.
- Provider shutdown runs from application lifespan.
- Export uses plaintext only for the isolated local Compose network; production
  deployments should use authenticated TLS.
- Credentials belong in environment variables or a secret manager.
- Request fields have size limits at the API boundary.
- Collector memory limiting and batching protect the telemetry pipeline.
- `/health` and `/metrics` are excluded from tracing to reduce noise.

## Span hierarchy

```mermaid
flowchart TD
    Request[POST /tasks] --> Wait[queue_wait]
    Request --> Run[run_task]
    Run --> Plan[stage.plan]
    Plan --> PlanLLM[llm_call]
    Run --> Tools[stage.tool_execution]
    Tools --> Search[tool.search]
    Tools --> Database[tool.database_lookup]
    Tools --> Calculator[tool.calculator]
    Run --> Summary[stage.summarize]
    Summary --> SummaryLLM[llm_call]
    Run --> Validation[stage.validation]
    Validation --> ValidationLLM[llm_call]
    PlanLLM -. retry events .-> PlanLLM
    SummaryLLM -. retry events .-> SummaryLLM
    ValidationLLM -. retry events .-> ValidationLLM
    Run -. deferred after response .-> Validation
```

`stage.validation` may complete after the HTTP response is sent; it runs in a
tracked background task under the captured request trace context.
