"""Phase 2 BFF middleware: security headers, rate limiting, structured logging, metrics, circuit breaker."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import logging
import os
import time
import uuid
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("globalvalue.bff")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


@dataclass
class CircuitBreaker:
    """Protects BFF from hammering failing/misconfigured upstream APIs."""

    failure_threshold: int = 3
    cooldown_seconds: int = 300
    _failures: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    _opened_until: dict[str, float] = field(default_factory=dict)

    def is_open(self, provider: str) -> bool:
        until = self._opened_until.get(provider)
        if until is None:
            return False
        if time.monotonic() >= until:
            self._opened_until.pop(provider, None)
            self._failures[provider] = 0
            return False
        return True

    def record_success(self, provider: str) -> None:
        self._failures[provider] = 0
        self._opened_until.pop(provider, None)

    def record_failure(self, provider: str) -> None:
        self._failures[provider] += 1
        if self._failures[provider] >= self.failure_threshold:
            self._opened_until[provider] = time.monotonic() + self.cooldown_seconds

    def snapshot(self) -> dict[str, Any]:
        now = time.monotonic()
        return {
            provider: {
                "failures": count,
                "open": self.is_open(provider),
                "retry_in_seconds": max(0, int(self._opened_until.get(provider, 0) - now)),
            }
            for provider, count in self._failures.items()
        }


class MetricsCollector:
    """In-memory observability metrics exposed at GET /metrics."""

    def __init__(self) -> None:
        self.total_requests = 0
        self.error_count = 0
        self.latencies_ms: deque[float] = deque(maxlen=500)
        self.by_path: dict[str, int] = defaultdict(int)
        self.started_at = datetime.now(timezone.utc).isoformat()

    def record(self, path: str, status_code: int, latency_ms: float) -> None:
        self.total_requests += 1
        if status_code >= 400:
            self.error_count += 1
        self.latencies_ms.append(latency_ms)
        self.by_path[path] += 1

    def snapshot(self) -> dict[str, Any]:
        lats = sorted(self.latencies_ms)
        avg = round(sum(lats) / len(lats), 2) if lats else 0.0
        p95 = round(lats[int(len(lats) * 0.95)], 2) if lats else 0.0
        return {
            "started_at": self.started_at,
            "total_requests": self.total_requests,
            "error_count": self.error_count,
            "latency_ms_avg": avg,
            "latency_ms_p95": p95,
            "top_paths": dict(sorted(self.by_path.items(), key=lambda kv: kv[1], reverse=True)[:10]),
        }


class SecurityAndObservabilityMiddleware(BaseHTTPMiddleware):
    """Adds X-Request-ID, security headers, sliding-window rate limiting, and structured JSON logs."""

    def __init__(self, app: Any, metrics: MetricsCollector) -> None:
        super().__init__(app)
        self.metrics = metrics
        self.rate_limit_per_min = int(os.getenv("RATE_LIMIT_PER_MIN", "240"))
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        client_ip = request.client.host if request.client else "local"
        now = time.monotonic()

        # Sliding-window rate limit (bypass /health and /metrics)
        if request.url.path not in ("/health", "/metrics"):
            bucket = self._hits[client_ip]
            while bucket and now - bucket[0] > 60.0:
                bucket.popleft()
            if len(bucket) >= self.rate_limit_per_min:
                return JSONResponse(
                    status_code=429,
                    content={
                        "code": "RATE_LIMITED",
                        "message": "Has realizado demasiadas consultas seguidas.",
                        "action": "Espera unos segundos y vuelve a intentarlo.",
                        "request_id": req_id,
                    },
                    headers={"Retry-After": "30", "X-Request-ID": req_id},
                )
            bucket.append(now)

        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        self.metrics.record(request.url.path, response.status_code, latency_ms)

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if any(seg in request.url.path for seg in ("/quotes/", "/charts/", "/stream/")):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"

        logger.info(
            json.dumps(
                {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "request_id": req_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "latency_ms": latency_ms,
                }
            )
        )
        return response
