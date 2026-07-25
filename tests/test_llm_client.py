"""Unit tests for LLM client token accounting."""

from __future__ import annotations

from src.llm_client import success_token_accounting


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
