# Production Readiness — Agent Execution Service

Recommendations for operating at scale on GCP/Kubernetes, based on Phases 1–4
findings (`DIAGNOSIS.md`, `OBSERVABILITY.md`).

## SLIs and SLOs

| SLI | Prometheus definition | SLO | Rationale |
| --- | --- | --- | --- |
| **Availability** | `sum(rate(task_requests_total{status="completed"}[5m])) / sum(rate(task_requests_total[5m]))` | ≥ 99.5% / 30d | Core success rate |
| **Latency** | `histogram_quantile(0.99, sum(rate(task_duration_seconds_bucket[5m])) by (le))` | P99 < 15s | Post-fix soak baseline 11.7s |
| **Queue fairness** | `histogram_quantile(0.95, sum(rate(task_queue_wait_seconds_bucket[5m])) by (le, tenant_id))` | P95 < 5s / tenant | Matches fail-fast 503 threshold |
| **Correctness** | `rate(task_result_empty_total[5m])` | = 0 | Silent-data bug detector |
| **Downstream health** | `sum(rate(llm_retries_total[5m])) by (status_code)` | 429 < 0.2/s | Retry storms → tail latency |
| **Cost** | `sum(rate(llm_tokens_total[5m])) by (tenant_id, token_type)` | Per-tenant budget alerts | Chargeback and anomaly detection |

Error budget: 0.5% monthly ≈ 3.6h downtime. Alert when 50% consumed in 7 days.

## Alerts

**Page (wake someone)**

| Alert | Condition (10–15m) | Action |
| --- | --- | --- |
| High failure rate | `failed / total > 0.10` | Check LLM health, capacity 503s, rollback |
| P99 SLO burn | P99 duration > 20s | Correlate `llm_retries_total`, `queue_wait_in_flight` |
| Silent empty results | `increase(task_result_empty_total[5m]) > 0` | Trace via `task_id` in logs |

**Ticket (next day)**

| Alert | Condition | Action |
| --- | --- | --- |
| Queue rejections | `rate(queue_wait_rejected_total[5m]) > 0.5` | Scale replicas or raise `MAX_CONCURRENT_TASKS` |
| Retry storm | `rate(llm_retries_total[5m]) > 1.0` | Check downstream provider health |
| Memory growth | `collection_size{task_store} > 4500` or RSS +10%/1h | Approaching FIFO cap; plan external store |
| Cache collapse | hit ratio < 5% for 1h | Traffic pattern or eviction pressure |
| Token spike | tenant rate > 3× 7d baseline | Cost anomaly or abuse |

**Runbook anchors:** Prometheus (slice by `tenant_id`, `stage`) → Jaeger (`service=agent-service error=true`) → logs (`event=task.failed`, `llm_call.exhausted`).

## GCP / Kubernetes changes

**Compute:** HPA on `active_tasks_in_flight` or request rate; PodDisruptionBudget `minAvailable: 1`; `/health` probes; resource limits tuned from soak RSS.

**State externalization (required for multi-replica):**

| In-memory | Replace with | If skipped |
| --- | --- | --- |
| `task_store` | Memorystore Redis / Firestore | `GET /tasks/{id}` 404 on wrong pod |
| `_response_cache` | Redis + TTL | LLM cost spike from cache misses |
| `_execution_log` | BigQuery / Cloud Logging export | Audit trail lost on restart |

FIFO caps (Phase 4) are a single-instance safety net, not cross-replica state.

**Observability:** Jaeger → Cloud Trace; Prometheus → Cloud Monitoring / Managed Prometheus; JSON stdout → Cloud Logging. Switch exporters in `otel-collector-config.yaml` — app code unchanged.

**Security:** JWT/API gateway for `tenant_id`; Secret Manager + Workload Identity; VPC + private GKE.

**Async API (high scale follow-on):** `POST /tasks` → 202 + poll `GET /tasks/{id}`; requires external `task_store`.

## Deferred (not changing now)

| Item | Reason |
| --- | --- |
| Mock LLM unreliability | Intentional fault injector |
| 429 vs 500 retry split | Low soak volume; split when provider enforces `Retry-After` |
| Validation gating | Product decision; async fix preserves cost visibility |
| External Redis/Postgres | Out of observability scope; documented above for prod |

## Key env vars

| Variable | Default | Production note |
| --- | --- | --- |
| `MAX_CONCURRENT_TASKS` | 5 | Scale with replica count |
| `TENANT_MAX_CONCURRENT` | 3 | Noisy-neighbor protection |
| `QUEUE_WAIT_TIMEOUT_SECONDS` | 5 | Fail-fast threshold |
| `RETRY_MAX_WALL_SECONDS` | 8 | Caps retry tail |
| `MAX_TASK_STORE_ENTRIES` | 5000 | Until externalized |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | (empty) | Collector sidecar in K8s |

See `DIAGNOSIS.md` for evidence-backed before/after measurements.
