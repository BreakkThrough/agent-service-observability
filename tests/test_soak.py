"""Sustained load soak test — duration-based, skewed tenant mix, steady rate.

Run after starting the platform:

    python -m tests.test_soak

Environment overrides:
    SOAK_DURATION_SECONDS   (default 900 = 15 min)
    SOAK_TARGET_RPS         (default 2.0)
    SOAK_CONCURRENCY        (default 15)
    SOAK_NOISY_FRACTION     (default 0.70 — share sent to tenant-noisy)
    SOAK_RESULTS_JSON       (optional path to write per-request JSON)
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

BASE_URL = os.getenv("SOAK_BASE_URL", "http://localhost:8080")
DURATION_SECONDS = int(os.getenv("SOAK_DURATION_SECONDS", "900"))
TARGET_RPS = float(os.getenv("SOAK_TARGET_RPS", "2.0"))
CONCURRENCY = int(os.getenv("SOAK_CONCURRENCY", "15"))
NOISY_FRACTION = float(os.getenv("SOAK_NOISY_FRACTION", "0.70"))

NOISY_TENANT = "tenant-noisy"
QUIET_TENANTS = ["tenant-alpha", "tenant-beta"]
TENANTS = [NOISY_TENANT, *QUIET_TENANTS]
PRIORITIES = ["urgent", "normal", "low"]

TASK_TEMPLATES = [
    "Analyse quarterly revenue report for {tenant}",
    "Summarise customer feedback from last week for {tenant}",
    "Generate sales forecast for next quarter for {tenant}",
    "Review compliance documentation for {tenant}",
    "Prepare executive briefing on market trends for {tenant}",
    "Audit expense reports from last month for {tenant}",
    "Draft response to partner inquiry for {tenant}",
    "Evaluate vendor proposals for {tenant}",
    "Create onboarding checklist for new hires at {tenant}",
    "Analyse support ticket trends for {tenant}",
]


def pick_tenant() -> str:
    if random.random() < NOISY_FRACTION:
        return NOISY_TENANT
    return random.choice(QUIET_TENANTS)


async def send_task(client: httpx.AsyncClient, idx: int) -> dict:
    tenant = pick_tenant()
    priority = random.choice(PRIORITIES)
    template = random.choice(TASK_TEMPLATES)
    if random.random() < 0.3:
        description = template.format(tenant=tenant)
    else:
        description = f"[Soak-{idx:05d}] {template.format(tenant=tenant)}"

    payload = {
        "task_description": description,
        "tenant_id": tenant,
        "priority": priority,
    }
    sent_at = time.time()
    sent_iso = datetime.fromtimestamp(sent_at, tz=timezone.utc).isoformat()
    start = time.perf_counter()
    try:
        resp = await client.post(f"{BASE_URL}/tasks", json=payload, timeout=120)
        elapsed = time.perf_counter() - start
        data = resp.json()
        status = data.get("status", "unknown")
        has_result = bool(data.get("result"))
        tokens = data.get("token_usage", {})
        print(
            f"[{idx:05d}] ts={sent_iso} tenant={tenant:<14s} priority={priority:<7s} "
            f"status={status:<10s} has_result={has_result}  "
            f"tokens={tokens}  {elapsed:.2f}s"
        )
        return {
            "idx": idx,
            "sent_at": sent_at,
            "sent_iso": sent_iso,
            "status": status,
            "elapsed": elapsed,
            "tenant": tenant,
            "priority": priority,
            "has_result": has_result,
            "tokens": tokens,
            "http_status": resp.status_code,
        }
    except Exception as e:
        elapsed = time.perf_counter() - start
        print(
            f"[{idx:05d}] ts={sent_iso} tenant={tenant:<14s} priority={priority:<7s} "
            f"ERROR={e}  {elapsed:.2f}s"
        )
        return {
            "idx": idx,
            "sent_at": sent_at,
            "sent_iso": sent_iso,
            "status": "error",
            "elapsed": elapsed,
            "tenant": tenant,
            "priority": priority,
            "has_result": False,
            "tokens": {},
            "http_status": 0,
            "error": str(e),
        }


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(len(ordered) * pct))
    return ordered[idx]


def summarize_window(results: list[dict], label: str) -> None:
    if not results:
        print(f"\n{label}: no results")
        return

    latencies = [r["elapsed"] for r in results]
    completed = [r for r in results if r["status"] == "completed"]
    failed = [r for r in results if r["status"] == "failed"]
    errors = [r for r in results if r["status"] == "error"]

    print(f"\n{label}")
    print("-" * len(label))
    print(
        f"  n={len(results)}  completed={len(completed)}  "
        f"failed={len(failed)}  errors={len(errors)}"
    )
    print(
        f"  P50={percentile(latencies, 0.50):.2f}s  "
        f"P95={percentile(latencies, 0.95):.2f}s  "
        f"P99={percentile(latencies, 0.99):.2f}s  "
        f"max={max(latencies):.2f}s"
    )

    for tenant in TENANTS:
        tenant_rows = [r for r in results if r["tenant"] == tenant]
        if not tenant_rows:
            continue
        tenant_lat = [r["elapsed"] for r in tenant_rows]
        print(
            f"  {tenant}: n={len(tenant_rows)}  "
            f"P95={percentile(tenant_lat, 0.95):.2f}s  "
            f"P99={percentile(tenant_lat, 0.99):.2f}s"
        )


async def main() -> None:
    interval = 1.0 / TARGET_RPS if TARGET_RPS > 0 else 1.0
    sem = asyncio.Semaphore(CONCURRENCY)
    results: list[dict] = []
    idx = 0
    run_started = time.time()
    run_deadline = run_started + DURATION_SECONDS

    print("=" * 60)
    print("SOAK TEST")
    print("=" * 60)
    print(f"Duration:      {DURATION_SECONDS}s ({DURATION_SECONDS / 60:.1f} min)")
    print(f"Target rate:   {TARGET_RPS} req/s (interval {interval:.2f}s)")
    print(f"Concurrency:   {CONCURRENCY}")
    print(f"Noisy tenant:  {NOISY_TENANT} ({NOISY_FRACTION:.0%} of traffic)")
    print(f"Quiet tenants: {', '.join(QUIET_TENANTS)}")
    print(f"Base URL:      {BASE_URL}")
    print("=" * 60)

    async with httpx.AsyncClient() as client:
        in_flight: set[asyncio.Task] = set()

        def _store(task: asyncio.Task) -> None:
            in_flight.discard(task)
            if task.cancelled():
                return
            exc = task.exception()
            if exc is not None:
                return
            value = task.result()
            if isinstance(value, dict):
                results.append(value)

        while time.time() < run_deadline:
            tick_start = time.time()

            async def bounded(task_idx: int) -> dict:
                async with sem:
                    return await send_task(client, task_idx)

            task = asyncio.create_task(bounded(idx))
            in_flight.add(task)
            task.add_done_callback(_store)
            idx += 1

            elapsed_tick = time.time() - tick_start
            sleep_for = max(0.0, interval - elapsed_tick)
            if sleep_for:
                await asyncio.sleep(sleep_for)

        if in_flight:
            print(f"\nWaiting for {len(in_flight)} in-flight requests...")
            await asyncio.gather(*in_flight, return_exceptions=True)

    results.sort(key=lambda r: r["sent_at"])
    run_ended = time.time()
    window = run_ended - run_started

    print("\n" + "=" * 60)
    print("SOAK TEST SUMMARY")
    print("=" * 60)
    print(f"Wall time:       {window:.1f}s")
    print(f"Requests sent:   {len(results)}")
    print(f"Effective RPS:   {len(results) / window:.2f}")

    summarize_window(results, "Overall")

    first_cutoff = run_started + 120
    last_cutoff = run_ended - 120
    summarize_window(
        [r for r in results if r["sent_at"] <= first_cutoff],
        "First 2 minutes",
    )
    summarize_window(
        [r for r in results if r["sent_at"] >= last_cutoff],
        "Last 2 minutes",
    )

    out_path = os.getenv("SOAK_RESULTS_JSON")
    if out_path:
        Path(out_path).write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"\nWrote per-request results -> {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
