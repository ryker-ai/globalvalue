"""GlobalValue data_sources package.

Unified, BFF-only connectors for all 2026 free-tier data sources with
TTL caching, source attribution, timestamps, delayed flags, and strict
'datos insuficientes' honesty when data is unavailable.
"""

from .cache import DataFreshness, TTLCache
from .registry import DATA_SOURCE_SPECS, DataSourceRegistry

__all__ = ["DataFreshness", "TTLCache", "DATA_SOURCE_SPECS", "DataSourceRegistry"]
