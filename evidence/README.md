# Evidence index

Evidence is separated first by measurement phase, then by review priority.

## Review order

1. [`before/00-high-priority/`](before/00-high-priority/) — curated evidence for each confirmed issue.
2. [`before/10-supporting/`](before/10-supporting/) — complete raw exports and supporting charts.
3. [`after/`](after/) — post-fix Phase 3 measurements (same workload and configuration).

## Phase labels

- **Before:** captured from the live pre-fix stack on 2026-07-25.
- **After:** captured from the live post-fix stack on 2026-07-25 (3 rounds × 100 requests, concurrency 15).
- **Sustained:** Phase 4 soak test (`python -m tests.test_soak`, 15 min steady rate, skewed `tenant-noisy`).
- **Engineered reproduction:** Issue 3 uses a selective summarize-failure stub and is explicitly separated from organic load evidence.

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
| `10-supporting/prometheus/` | `post_fix_instant.json` PromQL snapshot |

See [`DIAGNOSIS.md`](../DIAGNOSIS.md) for findings, trace IDs, measurements, and fix details.
