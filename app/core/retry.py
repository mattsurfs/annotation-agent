from __future__ import annotations

import time
from typing import Callable, TypeVar

T = TypeVar("T")


def with_retry(fn: Callable[[], T], retries: int = 3, backoff_seconds: float = 0.5) -> T:
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt == retries:
                raise
            time.sleep(backoff_seconds * attempt)
    if last_exc:
        raise last_exc
    raise RuntimeError("Retry function failed unexpectedly")
