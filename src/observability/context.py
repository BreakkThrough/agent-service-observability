"""Request-scoped context for correlating logs with traces.

Uses contextvars so concurrent asyncio tasks each keep their own
tenant/task/stage without leaking across requests (security + correctness).
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Generator, Iterator


_task_id: ContextVar[str | None] = ContextVar("obs_task_id", default=None)
_tenant_id: ContextVar[str | None] = ContextVar("obs_tenant_id", default=None)
_priority: ContextVar[str | None] = ContextVar("obs_priority", default=None)
_stage: ContextVar[str | None] = ContextVar("obs_stage", default=None)


@dataclass(frozen=True, slots=True)
class RequestContextSnapshot:
    """Immutable view of the current request context."""

    task_id: str | None = None
    tenant_id: str | None = None
    priority: str | None = None
    stage: str | None = None


class RequestContext:
    """Facade over contextvars — single place to bind/clear request fields."""

    @staticmethod
    def get() -> RequestContextSnapshot:
        return RequestContextSnapshot(
            task_id=_task_id.get(),
            tenant_id=_tenant_id.get(),
            priority=_priority.get(),
            stage=_stage.get(),
        )

    @staticmethod
    def set_task(
        *,
        task_id: str,
        tenant_id: str,
        priority: str,
    ) -> tuple[Token, Token, Token]:
        return (
            _task_id.set(task_id),
            _tenant_id.set(tenant_id),
            _priority.set(priority),
        )

    @staticmethod
    def reset_task(tokens: tuple[Token, Token, Token]) -> None:
        _task_id.reset(tokens[0])
        _tenant_id.reset(tokens[1])
        _priority.reset(tokens[2])

    @staticmethod
    def set_stage(stage: str) -> Token:
        return _stage.set(stage)

    @staticmethod
    def reset_stage(token: Token) -> None:
        _stage.reset(token)

    @staticmethod
    @contextmanager
    def bind(
        *,
        task_id: str,
        tenant_id: str,
        priority: str,
    ) -> Generator[None, None, None]:
        tokens = RequestContext.set_task(
            task_id=task_id, tenant_id=tenant_id, priority=priority,
        )
        try:
            yield
        finally:
            RequestContext.reset_task(tokens)

    @staticmethod
    @contextmanager
    def stage(stage: str) -> Iterator[None]:
        token = RequestContext.set_stage(stage)
        try:
            yield
        finally:
            RequestContext.reset_stage(token)
