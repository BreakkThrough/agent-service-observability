# After evidence — Phase 3 post-fix measurements

Captured from the live post-fix stack on **2026-07-25** using the same workload as
`evidence/before/` (3 rounds × 100 requests, concurrency 15).

## Per-issue artifacts

| Issue | Path | Key proof |
| ----- | ---- | --------- |
| 1 — tenant queue / fail-fast | `01-tenant-queue-timeout/` | Jaeger trace `502da224…` — sub-second `queue_wait` |
| 2 — async validation | `02-unused-validation-cost/` | Jaeger trace `9a3405ae…` — `stage.validation` attached after response |
| 3 — swallowed summarize failure | `03-swallowed-summary-failure/` | Repro response `status=failed`, trace `3ab364e5…`, pytest output |
| 4 — retry token accounting | `04-retry-token-accounting/` | Jaeger trace `8c476e06…` — retry estimate separated from billed tokens |

## Supporting exports

| Path | Contents |
| ---- | -------- |
| `10-supporting/load-tests/load_round{1,2,3}.txt` | Console summaries (503 fail-fast at ~5s, no 30s timeouts) |
| `10-supporting/prometheus/post_fix_instant.json` | PromQL instant snapshot (P95 queue 4.75s, P95 duration 15.0s, rejected 28) |
| `10-supporting/prometheus/charts/` | Post-fix PNG charts (`p95_queue_vs_duration.png`, etc.) |

## Regenerate charts

With the stack running:

```bash
python scripts/plot_metrics.py --out-dir evidence/after/10-supporting/prometheus
```

See [`../README.md`](../README.md) and [`DIAGNOSIS.md`](../../DIAGNOSIS.md) for
before/after numbers and trace IDs.
