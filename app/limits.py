"""Límite de peticiones por cliente. En memoria: vale para un solo proceso."""

from collections import defaultdict, deque
from time import monotonic

from fastapi import HTTPException, Request

from app.config import settings

_hits: defaultdict[str, deque[float]] = defaultdict(deque)


def allow(key: str, limit: int, now: float) -> bool:
    """Ventana deslizante de un minuto."""
    hits = _hits[key]
    while hits and now - hits[0] >= 60:
        hits.popleft()
    if len(hits) >= limit:
        return False
    hits.append(now)
    return True


def reset() -> None:
    _hits.clear()


def rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    if not allow(client, settings.rate_limit_per_minute, monotonic()):
        raise HTTPException(
            status_code=429,
            detail="Demasiadas peticiones. Espera un minuto.",
            headers={"Retry-After": "60"},
        )
