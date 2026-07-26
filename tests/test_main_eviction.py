"""Unit tests for in-memory collection bounds."""

from __future__ import annotations

from src.main import _evict_oldest


def test_evict_oldest_removes_fifo_entries():
    store: dict[str, int] = {"a": 1, "b": 2, "c": 3, "d": 4}
    _evict_oldest(store, max_entries=2)
    assert len(store) == 2
    assert "a" not in store
    assert "b" not in store
    assert "c" in store
    assert "d" in store


def test_evict_oldest_noop_when_under_cap():
    store: dict[str, int] = {"only": 1}
    _evict_oldest(store, max_entries=10)
    assert store == {"only": 1}
