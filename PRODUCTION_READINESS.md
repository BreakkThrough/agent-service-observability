# Production Readiness — Agent Execution Service

One-page recommendations for operating this service at scale on GCP/Kubernetes, based on observability findings from Phases 1–4 (`DIAGNOSIS.md`, `OBSERVABILITY.md`).

---

## SLIs and SLOs

| SLI | Definition (Prometheus) | Proposed SLO | Rationale |
| --- | --- | --- | --- |
| **Availability** | `sum(rate(task_requests_total{status="completed"}[5m])) / sum(rate(task_requests_total[5m]))` | **≥ 99.5%** over 30 days | Core user-facing success rate; excludes client errors |
| **Latency (sync path)** | `histogram_quantile(0.99, sum(rate(task_duration_seconds_bucket[5m])) by (le))` | **P99 < 15s** | Matches post-fix soak baseline (11.7s P99); sync `POST /tasks` holds the connection |
| **Queue fairness** | `histogram_quantile(0.95, sum(rate(task_queue_wait_seconds_bucket[5m])) by (le, tenant_id))` | **P95 < 5s per tenant** | Fail-fast 503 at 5s; sustained P95 above this signals capacity or noisy-neighbor regression |
| **Correctness** | `rate(task_result_empty_total[5m])` | **= 0** | Any increment is a silent-data bug (Issue 3 class) |
| **Downstream health** | `sum(rate(llm_retries_total[5m])) by (status_code)` | **429 rate < 0.2/s** sustained | Upstream back-pressure; retry storms correlate with tail latency (Phase 4 Issue A) |
| **Cost efficiency** | `sum(rate(llm_tokens_total[5m])) by (tenant_id, token_type)` | Tenant budget alerts (see below) | Per-tenant token burn for chargeback and anomaly detection |

**Error budget:** 0.5% monthly availability ≈ 3.6 hours downtime. Burn alerts when 50% of monthly budget is consumed in 7 days.

---

## Alerts (what an on-call engineer needs at 3 AM)

Prioritized by blast radius — page for the first two, ticket for the rest.

### Page (wake someone)

| Alert | Condition | Why it matters |
| --- | --- | --- |
| **High task failure rate** | `sum(rate(task_requests_total{status="failed"}[5m])) / sum(rate(task_requests_total[5m])) > 0.10` for 10m | Mass failures — check LLM health, capacity 503s, deploy rollback |
| **P99 latency SLO burn** | `histogram_quantile(0.99, rate(task_duration_seconds_bucket[5m])) > 20` for 15m | User-visible slowness; correlate with `llm_retries_total`, `queue_wait_in_flight`, `active_tasks_in_flight` |
| **Silent empty results** | `increase(task_result_empty_total[5m]) > 0` | Correctness regression — trace exemplar via `task_id` in logs |

### Ticket (next business day)

| Alert | Condition | Why it matters |
| --- | --- | --- |
| **Queue rejections rising** | `sum(rate(queue_wait_rejected_total[5m])) > 0.5` for 30m | At capacity — scale replicas or raise `MAX_CONCURRENT_TASKS` |
| **Retry storm** | `sum(rate(llm_retries_total[5m])) > 1.0` for 15m | Downstream degradation; check mock-LLM / real provider health |
| **Memory growth** | `collection_size{collection="task_store"} > 4500` or RSS trend +10% over 1h | Approaching FIFO cap (5000); may need external store |
| **Cache hit ratio collapse** | `rate(cache_hits_total[5m]) / (rate(cache_hits_total[5m]) + rate(cache_misses_total[5m])) < 0.05` for 1h | Unexpected traffic pattern or cache eviction pressure |
| **Per-tenant token spike** | `sum(rate(llm_tokens_total[5m])) by (tenant_id) > 3× 7d baseline` | Cost anomaly or abuse |

### Runbook anchors (Jaeger + logs)

Every alert should link to:
1. **Grafana/Prometheus** dashboard sliced by `tenant_id`, `priority`, `stage`
2. **Jaeger** search: `service=agent-service error=true` or filter by `task_id` from log `trace_id`
3. **Logs** (Cloud Logging / Loki): `jsonPayload.event="task.failed"` or `llm_call.exhausted`

---

## GCP / Kubernetes changes for production

Current stack is single-replica Docker Compose with in-memory state. These are the minimum changes before handling real multi-tenant traffic — **not a redesign**, but hardening the existing architecture.

### Compute and scaling

```mermaid
flowchart TB
    subgraph gke [GKE]
        Ingress[Cloud Load Balancer]
        HPA[HPA on CPU + custom metric]
        Pod1[agent-service pod]
        Pod2[agent-service pod]
        PodN[agent-service pod N]
    end
    Ingress --> Pod1
    Ingress --> Pod2
    Ingress --> PodN
    HPA --> Pod1
    Pod1 --> Redis[(Memorystore Redis)]
    Pod2 --> Redis
    Pod1 --> LLM[LLM provider]
    Pod2 --> LLM
    Pod1 --> Collector[OTel Collector]
    Collector --> CloudTrace[Cloud Trace]
    Collector --> CloudMon[Cloud Monitoring]
```

| Change | Why | Effort |
| --- | --- | --- |
| **HPA on `active_tasks_in_flight` or request rate** | Scale before queue rejections spike | Low — custom metric from existing OTel/Prometheus |
| **PodDisruptionBudget `minAvailable: 1`** | Safe rollouts during deploys | Low |
| **`readinessProbe` / `livenessProbe` on `/health`** | Don't route to starting/crashed pods | Low — endpoint exists |
| **Resource requests/limits** | Prevent noisy-neighbor between pods on a node; size for LLM retry tail | Medium — tune from soak RSS data |

### State externalization (required for multi-replica)

| In-memory today | Production replacement | Impact if skipped |
| --- | --- | --- |
| `task_store` | **Cloud Memorystore (Redis)** or **Firestore** | `GET /tasks/{id}` returns 404 on wrong pod |
| `_response_cache` | **Redis** with TTL | Cache misses on every replica → LLM cost spike |
| `_execution_log` | **BigQuery** or **Cloud Logging** structured export | Audit trail lost on restart |

FIFO caps (Phase 4 fix) are a safety net for single-instance; they do **not** replace shared state across replicas.

### Observability on GCP

| Component | Local (today) | GCP production |
| --- | --- | --- |
| Traces | Jaeger | **Cloud Trace** via OTel Collector `googlecloud` exporter |
| Metrics | Prometheus scrape | **Cloud Monitoring** via OTel Collector or **Managed Prometheus** |
| Logs | JSON stdout | **Cloud Logging** (structured JSON + `trace_id` correlation) |
| Collector | Single container | **DaemonSet** or **GKE sidecar** per pod; HA via multiple replicas |

Switch exporters in `otel-collector-config.yaml` — application code unchanged (vendor-neutral OTel APIs).

### Security and multi-tenancy

| Gap | Recommendation |
| --- | --- |
| No auth on `tenant_id` | **Cloud IAP** or API gateway with JWT; validate `tenant_id` claim matches caller |
| Secrets in env | **Secret Manager** + Workload Identity; mount as env or file |
| Network | **VPC** + private GKE; LLM egress via Cloud NAT or Private Service Connect |

### Async API (recommended at high scale, not required now)

Sync `POST /tasks` holds connections for seconds. At materially higher concurrency:
- Return **202 Accepted** + `task_id` immediately
- Client polls `GET /tasks/{id}` or receives webhook
- Requires external `task_store` (above) — natural follow-on, not a rewrite

---

## What we would **not** change yet

Based on Phase 4 triage — fixes already in place, defer the rest:

| Item | Status | Defer reason |
| --- | --- | --- |
| Mock LLM unreliability | Intentional | Fault injector for dev/test |
| Uniform 429 vs 500 retry policy | Documented trade-off | Low volume in soak; split when real provider enforces `Retry-After` |
| Validation async (no gating) | Fixed Phase 3 | Cost preserved, latency removed; gating is a product decision |
| External Redis/Postgres | Not implemented | Out of scope for observability exercise; documented here for prod |

---

## Quick reference — key env vars for production tuning

| Variable | Default | Production note |
| --- | --- | --- |
| `MAX_CONCURRENT_TASKS` | 5 | Scale with pod count × target concurrency per replica |
| `TENANT_MAX_CONCURRENT` | 3 | Prevents one tenant consuming all global slots |
| `QUEUE_WAIT_TIMEOUT_SECONDS` | 5 | Fail-fast; tune with SLO for queue wait |
| `RETRY_MAX_WALL_SECONDS` | 8 | Caps retry tail; prevents semaphore slot hoarding |
| `MAX_TASK_STORE_ENTRIES` | 5000 | Safety cap until externalized |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | (empty) | Set to Collector sidecar in K8s |

See `DIAGNOSIS.md` for evidence-backed before/after measurements for each fix.
