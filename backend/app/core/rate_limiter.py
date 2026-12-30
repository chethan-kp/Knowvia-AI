
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException


_requests: dict[str, deque[float]] = {}
_lock = Lock()


def enforce_rate_limit(
    identifier: str,
    limit: int = 10,
    window_seconds: int = 60
) -> None:
    """Apply an in-memory sliding-window request limit."""

    now = monotonic()
    cutoff = now - window_seconds

    with _lock:

        # Remove expired entries for this visitor.
        requests = _requests.setdefault(
            identifier,
            deque()
        )

        while requests and requests[0] <= cutoff:
            requests.popleft()

        # Reject excessive requests.
        if len(requests) >= limit:

            retry_after = max(
                1,
                int(window_seconds - (now - requests[0])) + 1
            )

            raise HTTPException(
                status_code=429,
                detail="Too many chatbot requests. Please try again later.",
                headers={
                    "Retry-After": str(retry_after)
                }
            )

        requests.append(now)

        # Periodically remove inactive visitor records.
        if len(_requests) > 10000:

            stale_keys = [
                key
                for key, timestamps in _requests.items()
                if not timestamps or timestamps[-1] <= cutoff
            ]

            for key in stale_keys:
                _requests.pop(key, None)
