"""In-memory TTL cache with mandatory source and freshness metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Generic, Optional, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class DataFreshness:
    """Audit metadata attached to every dataset returned by GlobalValue."""

    source: str
    fetched_at: datetime
    ttl_seconds: int
    is_delayed: bool = False
    delay_note: Optional[str] = None
    status: str = "ok"  # ok | delayed | insufficient_data | error

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.fetched_at + timedelta(seconds=self.ttl_seconds)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "fetched_at": self.fetched_at.isoformat(),
            "ttl_seconds": self.ttl_seconds,
            "is_delayed": self.is_delayed,
            "delay_note": self.delay_note,
            "status": self.status,
        }


@dataclass
class CacheEntry(Generic[T]):
    value: T
    freshness: DataFreshness


class TTLCache:
    """Simple thread-safe-friendly TTL cache for BFF responses."""

    def __init__(self) -> None:
        self._store: dict[str, CacheEntry[Any]] = {}

    def get(self, key: str) -> Optional[CacheEntry[Any]]:
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.freshness.is_expired:
            self._store.pop(key, None)
            return None
        return entry

    def set(
        self,
        key: str,
        value: Any,
        *,
        source: str,
        ttl_seconds: int = 900,
        is_delayed: bool = False,
        delay_note: Optional[str] = None,
        status: str = "ok",
    ) -> CacheEntry[Any]:
        freshness = DataFreshness(
            source=source,
            fetched_at=datetime.now(timezone.utc),
            ttl_seconds=ttl_seconds,
            is_delayed=is_delayed,
            delay_note=delay_note,
            status=status,
        )
        entry = CacheEntry(value=value, freshness=freshness)
        self._store[key] = entry
        return entry

    def list_freshness(self) -> list[dict[str, Any]]:
        return [
            {"key": k, **v.freshness.to_dict()}
            for k, v in self._store.items()
            if not v.freshness.is_expired
        ]
