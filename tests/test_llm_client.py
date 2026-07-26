"""Unit tests for LLM client token accounting and retry budget."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.llm_client import call_llm, success_token_accounting


def test_success_token_accounting_uses_provider_tokens_only():
    data = {"prompt_tokens": 60, "completion_tokens": 20, "text": "ok"}
    prompt_tokens, retry_estimate = success_token_accounting(data, accumulated_tokens=60)
    assert prompt_tokens == 60
    assert retry_estimate == 60


def test_success_token_accounting_no_retry_estimate_when_zero():
    data = {"prompt_tokens": 42, "completion_tokens": 10, "text": "ok"}
    prompt_tokens, retry_estimate = success_token_accounting(data, accumulated_tokens=0)
    assert prompt_tokens == 42
    assert retry_estimate == 0


@pytest.mark.asyncio
async def test_call_llm_respects_retry_wall_clock_budget():
    """Retries must stop when RETRY_MAX_WALL_SECONDS is exhausted."""
    responses = []
    for _ in range(5):
        resp = MagicMock()
        resp.status_code = 500
        resp.json = MagicMock()
        responses.append(resp)

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(side_effect=responses)

    with patch("src.llm_client._get_client", return_value=mock_client):
        with patch("src.llm_client.RETRY_MAX_WALL_SECONDS", 0.01):
            with patch("src.llm_client.RETRY_BASE_DELAY", 1.0):
                with patch("src.llm_client._rate_limiter") as limiter:
                    limiter.acquire = AsyncMock()
                    result = await call_llm("short prompt", stage="plan")

    assert "error" in result
    assert mock_client.post.await_count == 1
