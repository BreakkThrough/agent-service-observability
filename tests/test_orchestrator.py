"""Unit tests for orchestrator pipeline behavior."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src.models import Priority, TaskStatus
from src.orchestrator import run_task


@pytest.mark.asyncio
async def test_summarize_exhaustion_returns_failed_without_validation():
    """Failed summarize must not run validation or return COMPLETED."""
    stages_called: list[str] = []

    async def fake_call_llm(*, prompt: str, max_tokens: int, stage: str) -> dict:
        stages_called.append(stage)
        if stage == "summarize":
            return {
                "error": "LLM returned 500",
                "text": "",
                "prompt_tokens": 99,
                "completion_tokens": 0,
            }
        return {
            "text": f"ok-{stage}",
            "prompt_tokens": 10,
            "completion_tokens": 5,
        }

    with patch("src.orchestrator.call_llm", side_effect=fake_call_llm):
        with patch("src.orchestrator.track_background_task") as track_mock:
            result = await run_task(
                task_id="task-1",
                description="test task",
                tenant_id="tenant-test",
                priority=Priority.NORMAL,
            )

    assert result.status == TaskStatus.FAILED
    assert result.error == "LLM returned 500"
    assert "validation" not in stages_called
    track_mock.assert_not_called()
    assert stages_called == ["plan", "summarize"]
