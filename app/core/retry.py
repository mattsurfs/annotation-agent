from __future__ import annotations

import time
from typing import Callable, TypeVar

from app.connectors.errors import RetryableConnectorError

T = TypeVar("T")


def with_retry(fn: Callable[[], T], retries: int = 3, backoff_seconds: float = 0.5) -> T:
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            is_retryable = isinstance(exc, RetryableConnectorError)
            if (attempt == retries) or (not is_retryable):
                raise
            sleep_s = backoff_seconds * attempt
            if isinstance(exc, RetryableConnectorError) and exc.retry_after_seconds:
                sleep_s = max(sleep_s, exc.retry_after_seconds)
            time.sleep(sleep_s)
    if last_exc:
        raise last_exc
    raise RuntimeError("Retry function failed unexpectedly")
