# Visualization and monitoring configs

This project uses **Prometheus + Jaeger + generated PNG charts** instead of
Grafana dashboards (Grafana was not required for the course scope).

## Infrastructure configs

| File | Purpose |
| ---- | ------- |
| [`docker-compose.yml`](../docker-compose.yml) | Full stack: agent-service, mock-llm, OTel Collector, Jaeger, Prometheus |
| [`prometheus.yml`](../prometheus.yml) | Scrapes `agent-service:8080/metrics` every 5s |
| [`otel-collector-config.yaml`](../otel-collector-config.yaml) | OTLP ingest → Jaeger (traces); batch processors; cloud-exporter placeholders |

## Live UIs

| UI | URL | Use for |
| -- | --- | ------- |
| Jaeger | http://localhost:16686 | Distributed traces, retry events, span timings |
| Prometheus | http://localhost:9090 | Ad-hoc PromQL, metric exploration |
| `/metrics` | http://localhost:8080/metrics | Raw OTel→Prometheus exposition |

## Chart generation

[`scripts/plot_metrics.py`](../scripts/plot_metrics.py) pulls Prometheus
`query_range` data and writes PNG charts into `evidence/*/prometheus/charts/`.

```bash
# Phase 2/3 burst load charts
python scripts/plot_metrics.py --out-dir evidence/before/10-supporting/prometheus

# Phase 4 sustained soak charts (15 min window)
python scripts/plot_metrics.py --profile sustained \
  --out-dir evidence/sustained/10-supporting/prometheus --window-minutes 18

# Post-fix sustained verification (5 min window)
python scripts/plot_metrics.py --profile sustained \
  --out-dir evidence/sustained-after/10-supporting/prometheus --window-minutes 8
```

Requires matplotlib (`pip install -r requirements-report.txt`) and a running
Prometheus at `localhost:9090`.

## Trace evidence collection

```bash
python scripts/collect_jaeger_evidence.py --out-dir evidence/before/10-supporting/jaeger
python scripts/collect_jaeger_evidence.py --sustained --out-dir evidence/sustained/10-supporting/jaeger
```

## Key PromQL queries (copy into Prometheus UI)

```promql
# P95 queue wait vs task duration
histogram_quantile(0.95, sum(rate(task_queue_wait_seconds_bucket[5m])) by (le))
histogram_quantile(0.95, sum(rate(task_duration_seconds_bucket[5m])) by (le))

# Per-tenant tail latency
histogram_quantile(0.99, sum(rate(task_duration_seconds_bucket[5m])) by (le, tenant_id))

# Retry rate by stage and status
sum(rate(llm_retries_total[1m])) by (stage, status_code)

# In-memory collection sizes
collection_size
```
