#!/usr/bin/env python3
"""Pull Prometheus query_range series and render PNG charts for DIAGNOSIS.md.

Usage:
    python scripts/plot_metrics.py

Requires matplotlib (see requirements-report.txt). Queries localhost:9090.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

PROM_URL = "http://localhost:9090"


def prom_query(expr: str) -> dict:
    qs = urllib.parse.urlencode({"query": expr})
    with urllib.request.urlopen(f"{PROM_URL}/api/v1/query?{qs}", timeout=30) as resp:
        return json.loads(resp.read().decode())


def prom_query_range(expr: str, start: float, end: float, step: str = "15s") -> dict:
    qs = urllib.parse.urlencode(
        {"query": expr, "start": start, "end": end, "step": step}
    )
    with urllib.request.urlopen(
        f"{PROM_URL}/api/v1/query_range?{qs}", timeout=60
    ) as resp:
        return json.loads(resp.read().decode())


def save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def series_points(result: dict) -> list[tuple[list[float], list[float], str]]:
    """Return list of (xs, ys, label) from a query_range response."""
    out = []
    for series in result.get("data", {}).get("result", []):
        metric = series.get("metric", {})
        label_bits = [f"{k}={v}" for k, v in sorted(metric.items()) if k != "__name__"]
        label = ", ".join(label_bits) if label_bits else metric.get("__name__", "value")
        xs, ys = [], []
        for ts, val in series.get("values", []):
            try:
                ys.append(float(val))
                xs.append(float(ts))
            except (TypeError, ValueError):
                continue
        if xs:
            out.append((xs, ys, label))
    return out


def plot_series(
    series_list: list[tuple[list[float], list[float], str]],
    title: str,
    ylabel: str,
    out_path: Path,
    t0: float,
) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 4.5))
    for xs, ys, label in series_list:
        ax.plot([(x - t0) / 60.0 for x in xs], ys, label=label[:60])
    ax.set_title(title)
    ax.set_xlabel("Minutes since window start")
    ax.set_ylabel(ylabel)
    if any(s[2] for s in series_list):
        ax.legend(fontsize=7, loc="best")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


QUERIES: list[tuple[str, str, str, str]] = [
    (
        "p95_queue_vs_duration",
        (
            "histogram_quantile(0.95, sum(rate(task_queue_wait_seconds_bucket[2m])) by (le))"
        ),
        "P95 queue wait (s)",
        "p95_queue_wait.png",
    ),
    (
        "p95_task_duration",
        (
            "histogram_quantile(0.95, sum(rate(task_duration_seconds_bucket[2m])) by (le))"
        ),
        "P95 task duration (s)",
        "p95_task_duration.png",
    ),
    (
        "queue_wait_in_flight",
        "queue_wait_in_flight",
        "Queue wait in flight",
        "queue_wait_in_flight.png",
    ),
    (
        "active_tasks_in_flight",
        "active_tasks_in_flight",
        "Active tasks",
        "active_tasks_in_flight.png",
    ),
    (
        "llm_retries_by_status",
        "sum(rate(llm_retries_total[2m])) by (stage, status_code)",
        "Retries / s",
        "llm_retries_by_status.png",
    ),
    (
        "llm_calls_by_stage",
        "sum(rate(llm_calls_total[2m])) by (stage, status_code)",
        "LLM calls / s",
        "llm_calls_by_stage.png",
    ),
    (
        "llm_tokens_by_type",
        "sum(rate(llm_tokens_total[2m])) by (token_type)",
        "Tokens / s",
        "llm_tokens_by_type.png",
    ),
    (
        "cache_hit_ratio",
        (
            "sum(rate(cache_hits_total[5m])) / "
            "(sum(rate(cache_hits_total[5m])) + sum(rate(cache_misses_total[5m])))"
        ),
        "Cache hit ratio",
        "cache_hit_ratio.png",
    ),
]

SUSTAINED_QUERIES: list[tuple[str, str, str, str]] = [
    *QUERIES,
    (
        "p99_task_duration",
        (
            "histogram_quantile(0.99, sum(rate(task_duration_seconds_bucket[1m])) by (le))"
        ),
        "P99 task duration (s)",
        "p99_task_duration.png",
    ),
    (
        "retry_rate_vs_p99",
        "sum(rate(llm_retries_total[1m]))",
        "Total retries / s",
        "retry_rate_total.png",
    ),
    (
        "p95_queue_wait_by_tenant",
        (
            "histogram_quantile(0.95, "
            "sum(rate(task_queue_wait_seconds_bucket[2m])) by (le, tenant_id))"
        ),
        "P95 queue wait by tenant (s)",
        "p95_queue_wait_by_tenant.png",
    ),
    (
        "p99_duration_by_tenant",
        (
            "histogram_quantile(0.99, "
            "sum(rate(task_duration_seconds_bucket[2m])) by (le, tenant_id))"
        ),
        "P99 duration by tenant (s)",
        "p99_duration_by_tenant.png",
    ),
    (
        "collection_sizes",
        "collection_size",
        "Collection entries",
        "collection_sizes.png",
    ),
    (
        "process_rss",
        'process_runtime_cpython_memory_bytes{type="rss"}',
        "RSS (bytes)",
        "process_rss.png",
    ),
]

INSTANT_QUERIES: list[tuple[str, str]] = [
    ("task_requests_by_status", "sum(task_requests_total) by (status)"),
    ("task_result_empty_by_tenant", "sum(task_result_empty_total) by (tenant_id)"),
    ("llm_calls_by_stage_status", "sum(llm_calls_total) by (stage, status_code)"),
    ("llm_retries_by_stage_status", "sum(llm_retries_total) by (stage, status_code)"),
    ("llm_tokens_by_type_tenant", "sum(llm_tokens_total) by (token_type, tenant_id)"),
    (
        "cache_hit_ratio_instant",
        "sum(cache_hits_total) / (sum(cache_hits_total) + sum(cache_misses_total))",
    ),
    (
        "p95_queue_wait_instant",
        "histogram_quantile(0.95, sum(rate(task_queue_wait_seconds_bucket[5m])) by (le))",
    ),
    (
        "p95_duration_instant",
        "histogram_quantile(0.95, sum(rate(task_duration_seconds_bucket[5m])) by (le))",
    ),
    (
        "p50_queue_wait_instant",
        "histogram_quantile(0.50, sum(rate(task_queue_wait_seconds_bucket[5m])) by (le))",
    ),
    (
        "p50_duration_instant",
        "histogram_quantile(0.50, sum(rate(task_duration_seconds_bucket[5m])) by (le))",
    ),
    (
        "avg_queue_wait",
        "sum(rate(task_queue_wait_seconds_sum[5m])) / sum(rate(task_queue_wait_seconds_count[5m]))",
    ),
    (
        "avg_duration",
        "sum(rate(task_duration_seconds_sum[5m])) / sum(rate(task_duration_seconds_count[5m]))",
    ),
    ("collection_sizes_instant", "collection_size"),
    ("process_rss_instant", 'process_runtime_cpython_memory_bytes{type="rss"}'),
    (
        "p99_duration_by_tenant_instant",
        (
            "histogram_quantile(0.99, "
            "sum(rate(task_duration_seconds_bucket[5m])) by (le, tenant_id))"
        ),
    ),
    (
        "p95_queue_wait_by_tenant_instant",
        (
            "histogram_quantile(0.95, "
            "sum(rate(task_queue_wait_seconds_bucket[5m])) by (le, tenant_id))"
        ),
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out-dir",
        default="evidence/before/10-supporting/prometheus",
        help="Base directory containing raw/ and charts/ subfolders",
    )
    parser.add_argument("--window-minutes", type=int, default=45)
    parser.add_argument(
        "--profile",
        choices=("default", "sustained"),
        default="default",
        help="Query set: default (Phase 2/3) or sustained (Phase 4 soak)",
    )
    parser.add_argument("--step", default="15s", help="Prometheus range query step")
    args = parser.parse_args()

    out = Path(args.out_dir)
    raw_out = out / "raw"
    chart_out = out / "charts"
    raw_out.mkdir(parents=True, exist_ok=True)
    chart_out.mkdir(parents=True, exist_ok=True)
    end = time.time()
    start = end - args.window_minutes * 60
    range_queries = SUSTAINED_QUERIES if args.profile == "sustained" else QUERIES

    # Combined P95 chart
    import matplotlib.pyplot as plt

    q_wait = prom_query_range(
        "histogram_quantile(0.95, sum(rate(task_queue_wait_seconds_bucket[2m])) by (le))",
        start,
        end,
    )
    q_dur = prom_query_range(
        "histogram_quantile(0.95, sum(rate(task_duration_seconds_bucket[2m])) by (le))",
        start,
        end,
    )
    save_json(raw_out / "prom_p95_queue_wait_range.json", q_wait)
    save_json(raw_out / "prom_p95_duration_range.json", q_dur)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    for result, label in ((q_wait, "P95 queue_wait"), (q_dur, "P95 task_duration")):
        for xs, ys, _ in series_points(result):
            ax.plot([(x - start) / 60.0 for x in xs], ys, label=label)
    ax.set_title("P95 queue wait vs total task duration")
    ax.set_xlabel("Minutes since window start")
    ax.set_ylabel("Seconds")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(chart_out / "p95_queue_vs_duration.png", dpi=120)
    plt.close(fig)

    for key, expr, ylabel, png_name in range_queries:
        result = prom_query_range(expr, start, end, step=args.step)
        save_json(raw_out / f"prom_{key}_range.json", result)
        pts = series_points(result)
        if pts:
            plot_series(pts, key.replace("_", " "), ylabel, chart_out / png_name, start)
        else:
            print(f"WARN: no series for {key}")

    instant: dict[str, dict] = {}
    for key, expr in INSTANT_QUERIES:
        payload = prom_query(expr)
        instant[key] = payload
        save_json(raw_out / f"prom_{key}.json", payload)

    save_json(raw_out / "prom_instant_bundle.json", instant)
    print(f"Wrote charts + JSON under {out.resolve()}")


if __name__ == "__main__":
    main()
