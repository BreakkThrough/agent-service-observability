"""Simulated tool execution layer.

Each tool simulates an external service call (search engine,
database, calculator, etc.) with realistic latency.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time

from src.observability import MetricLabel, SpanAttr, get_metrics, get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)

# Bounded set of known tools — keeps tool_name metric cardinality finite
_KNOWN_TOOLS = frozenset({"search", "database_lookup", "calculator"})


async def execute_tool(tool_name: str, args: dict) -> dict:
    """Execute a single tool and return its result."""
    metrics = get_metrics()
    safe_name = tool_name if tool_name in _KNOWN_TOOLS else "other"
    started = time.perf_counter()

    with tracer.start_as_current_span(f"tool.{safe_name}") as span:
        span.set_attributes(
            {
                SpanAttr.TOOL_NAME: safe_name,
                # Never put raw args (may contain PII) on the span
                "tool.args_keys": ",".join(sorted(args.keys()))[:128],
            }
        )
        latency_map = {
            "search": (0.1, 0.5),
            "database_lookup": (0.05, 0.2),
            "calculator": (0.01, 0.05),
        }
        low, high = latency_map.get(tool_name, (0.05, 0.3))
        await asyncio.sleep(random.uniform(low, high))

        result = {
            "tool": tool_name,
            "status": "success",
            "output": f"Result from {tool_name}",
        }
        duration = time.perf_counter() - started
        metrics.tool_duration.record(
            duration,
            {MetricLabel.TOOL_NAME: safe_name},
        )
        logger.info(
            "tool.executed",
            extra={
                "event": "tool.executed",
                "tool_name": safe_name,
                "duration_seconds": round(duration, 4),
                "status": "success",
            },
        )
        return result


async def execute_tools(tools: list[tuple[str, dict]]) -> list[dict]:
    """Execute multiple tools and return results in order.

    Args:
        tools: List of (tool_name, args) tuples to execute.

    Returns:
        Ordered list of tool execution results.
    """
    results = []
    for tool_name, args in tools:
        result = await execute_tool(tool_name, args)
        results.append(result)
    return results
