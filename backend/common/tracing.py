"""Langfuse tracing that no-ops gracefully when keys are absent or the package isn't installed.

Usage:
    from common.tracing import trace
    with trace("ingest", meeting_id=mid) as span:
        span.update(fact_count=len(facts))
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from common.logging import get_logger
from common.settings import get_settings

log = get_logger("tracing")


class _NoopSpan:
    def update(self, **_: Any) -> None:  # noqa: D401
        pass


@contextmanager
def trace(name: str, **metadata: Any) -> Iterator[Any]:
    """Yield a span-like object. If Langfuse is unconfigured, yields a no-op and records nothing."""
    settings = get_settings()
    if not settings.has_langfuse:
        yield _NoopSpan()
        return
    try:  # pragma: no cover - requires langfuse + keys
        from langfuse import Langfuse

        lf = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
        span = lf.trace(name=name, metadata=metadata)
        try:
            yield span
        finally:
            lf.flush()
    except Exception as exc:  # pragma: no cover
        log.warning("langfuse tracing failed (%s); continuing without tracing", exc)
        yield _NoopSpan()
