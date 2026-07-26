"""Unit tests for parallel tool execution."""

from __future__ import annotations

import asyncio
import time
from unittest.mock import patch

import pytest

from src.tool_executor import execute_tools


@pytest.mark.asyncio
async def test_execute_tools_runs_in_parallel_not_serial():
    """Parent wall time should be near max(child), not sum(children)."""
    sleep_durations = {"search": 0.15, "database_lookup": 0.10, "calculator": 0.05}
    serial_floor = sum(sleep_durations.values())  # 0.30s if sequential

    async def fake_execute_tool(tool_name: str, args: dict) -> dict:
        await asyncio.sleep(sleep_durations[tool_name])
        return {"tool": tool_name, "status": "success", "output": tool_name}

    tools = [
        ("search", {"query": "q"}),
        ("database_lookup", {"key": "k"}),
        ("calculator", {"expression": "1+1"}),
    ]

    with patch("src.tool_executor.execute_tool", side_effect=fake_execute_tool):
        started = time.perf_counter()
        results = await execute_tools(tools)
        elapsed = time.perf_counter() - started

    assert len(results) == 3
    assert [r["tool"] for r in results] == ["search", "database_lookup", "calculator"]
    # Parallel: ~0.15s (max child). Serial would be ~0.30s.
    assert elapsed < serial_floor * 0.75
