"""
Cache utility — simple in-memory cache with TTL for Streamlit sessions.
Avoids hitting APIs on every rerun while data stays fresh enough for a watch dashboard.
"""

import time
import hashlib
import json
from typing import Any, Optional, Callable


_CACHE: dict[str, dict] = {}

DEFAULT_TTL = 1800  # 30 minutes


def _make_key(*args) -> str:
    """Create a deterministic cache key from arguments."""
    raw = json.dumps(args, default=str, sort_keys=True)
    return hashlib.md5(raw.encode()).hexdigest()


def get(key: str) -> Optional[Any]:
    """Return cached value if still valid, else None."""
    entry = _CACHE.get(key)
    if entry is None:
        return None
    if time.time() > entry["expires_at"]:
        del _CACHE[key]
        return None
    return entry["value"]


def set(key: str, value: Any, ttl: int = DEFAULT_TTL) -> None:
    """Store a value in cache with TTL in seconds."""
    _CACHE[key] = {
        "value": value,
        "expires_at": time.time() + ttl,
        "cached_at": time.time(),
    }


def cached(ttl: int = DEFAULT_TTL):
    """
    Decorator: cache the return value of a function.

    Usage:
        @cached(ttl=600)
        def fetch_data(param):
            ...
    """
    def decorator(func: Callable):
        def wrapper(*args, **kwargs):
            key = _make_key(func.__name__, args, kwargs)
            result = get(key)
            if result is not None:
                return result
            result = func(*args, **kwargs)
            set(key, result, ttl)
            return result
        wrapper.__name__ = func.__name__
        return wrapper
    return decorator


def cache_age(key: str) -> Optional[float]:
    """Return age in seconds of a cached entry, or None if missing/expired."""
    entry = _CACHE.get(key)
    if entry is None:
        return None
    if time.time() > entry["expires_at"]:
        return None
    return time.time() - entry["cached_at"]


def clear_all() -> None:
    """Clear all cached data — used for manual refresh."""
    _CACHE.clear()


def format_age(seconds: float) -> str:
    """Human-readable cache age."""
    if seconds < 60:
        return f"{int(seconds)}s ago"
    elif seconds < 3600:
        return f"{int(seconds // 60)}min ago"
    else:
        return f"{seconds / 3600:.1f}h ago"
