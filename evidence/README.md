# Evidence index

Evidence is separated first by measurement phase, then by review priority.
Every number cited in [`DIAGNOSIS.md`](../DIAGNOSIS.md) maps to a file here.

## Review order

1. [`before/00-high-priority/`](before/00-high-priority/) — curated evidence for each confirmed issue.
2. [`before/10-supporting/`](before/10-supporting/) — complete raw exports and supporting charts.
3. [`after/`](after/) — Phase 3 post-fix burst measurements (same workload as before).
4. [`sustained/`](sustained/) — Phase 4 pre-fix 15 min soak.
5. [`sustained-after/`](sustained-after/) — Phase 4 post-fix 5 min verification soak.

## Phase labels

| Label | When | Workload |
| ----- | ---- | -------- |
| **Before** | 2026-07-25 | 3 × 100 requests, concurrency 15 |
| **After** | 2026-07-25 | Same burst load, all Phase 3 fixes applied |
| **Sustained** | 2026-07-26 | `python -m tests.test_soak` — 900s @ 2.0 req/s, 70% `tenant-noisy` |
| **Sustained-after** | 2026-07-26 | 300s @ 2.0 req/s, Phase 4 fixes applied |
| **Engineered reproduction** | 2026-07-25 | Issue 3 only — selective summarize-failure stub |

> **Note:** `sustained/10-supporting/load-tests/soak_console.txt` may contain a
> mid-file traceback from a failed earlier run attempt; the successful summary
> (n=1759) appears at the end of the file.

## Regenerate evidence

Requires a running stack (`docker compose up -d`):

```bash
# Burst load
python -m tests.test_load

# Sustained soak
SOAK_RESULTS_JSON=evidence/sustained/10-supporting/load-tests/soak_results.json \
  python -m tests.test_soak

# Prometheus charts
pip install -r requirements-report.txt
python scripts/plot_metrics.py --out-dir evidence/before/10-supporting/prometheus
python scripts/plot_metrics.py --profile sustained \
  --out-dir evidence/sustained/10-supporting/prometheus --window-minutes 18

# Jaeger exemplars
python scripts/collect_jaeger_evidence.py --out-dir evidence/before/10-supporting/jaeger
python scripts/collect_jaeger_evidence.py --sustained \
  --out-dir evidence/sustained/10-supporting/jaeger
```

See [`docs/visualization.md`](../docs/visualization.md) for full query reference.

## Sustained tree (`evidence/sustained/`)

| Path | Contents |
| ---- | -------- |
| `10-supporting/load-tests/` | Soak console summary + `soak_results.json` |
| `10-supporting/prometheus/` | Range queries + charts (`--profile sustained`) |
| `10-supporting/jaeger/` | Exemplar traces (retry, noisy tenant, quiet tenant, tool sum/max) |
| `01-retry-amplification/` | Retry rate vs tail latency evidence |
| `02-sequential-tools/` | Tool span duration arithmetic proof |
| `03-noisy-neighbor/` | Per-tenant p95/p99 under skewed load |
| `04-unbounded-memory/` | Collection-size gauges + RSS trend |

## After sustained tree (`evidence/sustained-after/`)

| Path | Contents |
| ---- | -------- |
| `10-supporting/load-tests/` | 5 min post-fix soak summary + JSON |
| `10-supporting/prometheus/` | Post-fix range queries + charts |
| `10-supporting/jaeger/` | Post-fix exemplars incl. parallel tool proof |

## After tree (`evidence/after/`)

| Path | Contents |
| ---- | -------- |
| `01-tenant-queue-timeout/` | Post-fix queue-wait Jaeger exemplar (`502da224…`) |
| `02-unused-validation-cost/` | Async validation trace still attached to parent (`9a3405ae…`) |
| `03-swallowed-summary-failure/` | Repro response (`status=failed`), trace, pytest regression output |
| `04-retry-token-accounting/` | Retry estimate separated from billed tokens (`8c476e06…`) |
| `10-supporting/load-tests/` | `load_round{1,2,3}.txt` console summaries |
| `10-supporting/prometheus/` | `post_fix_instant.json` PromQL snapshot + `charts/*.png` |

See [`DIAGNOSIS.md`](../DIAGNOSIS.md) for findings, trace IDs, measurements, and fix details.
