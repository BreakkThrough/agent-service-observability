"""Tracked background tasks for deferred pipeline work.

Validation runs after the HTTP response is sent; tasks are tracked here so
lifespan shutdown can await or cancel them with a bounded grace period.
"""

from __future__ import annotations

import asyncio
import logging

from src.config import VALIDATION_MAX_CONCURRENCY, VALIDATION_SHUTDOWN_GRACE_SECONDS

logger = logging.getLogger(__name__)

_validation_semaphore = asyncio.Semaphore(VALIDATION_MAX_CONCURRENCY)
_pending: set[asyncio.Task[None]] = set()


def track_background_task(coro) -> asyncio.Task[None]:
    """Schedule a coroutine and keep a strong reference until it completes."""
    task = asyncio.create_task(coro)
    _pending.add(task)
    task.add_done_callback(_pending.discard)
    return task


async def run_with_validation_limit(coro) -> None:
    async with _validation_semaphore:
        await coro


async def shutdown_background_tasks(
    grace_seconds: float = VALIDATION_SHUTDOWN_GRACE_SECONDS,
) -> None:
    if not _pending:
        return
    pending = list(_pending)
    logger.info(
        "background_tasks.shutdown",
        extra={"event": "background_tasks.shutdown", "pending": len(pending)},
    )
    done, not_done = await asyncio.wait(pending, timeout=grace_seconds)
    if not_done:
        for task in not_done:
            task.cancel()
        await asyncio.gather(*not_done, return_exceptions=True)
        logger.warning(
            "background_tasks.cancelled",
            extra={
                "event": "background_tasks.cancelled",
                "cancelled": len(not_done),
                "completed": len(done),
            },
        )
