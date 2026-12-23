"""Logs, request IDs, metrics and the liveness check.

Every service has its own copy of this file, so each can be built and deployed
alone. Keep the copies identical.
"""

import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "route"],
    # 0.3 is our target: 95% of requests within 300 ms.
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1, 2.5, 5, 10),
)

# Probes and scrapes run all day and would hide the real traffic.
QUIET_PATHS = {"/health/live", "/health/ready", "/metrics"}
SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9-]{1,64}")

logger = logging.getLogger("http")


class JsonFormatter(logging.Formatter):
    def __init__(self, service: str):
        super().__init__()
        self.service = service

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "service": self.service,
            "request_id": request_id_var.get(),
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def configure_logging(service: str, level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(service))
    logging.basicConfig(level=level.upper(), handlers=[handler], force=True)
    # Send the web server's own messages through our JSON handler.
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers.clear()
        logging.getLogger(name).propagate = True
    logging.getLogger("httpx2").setLevel(logging.WARNING)


def route_template(request: Request) -> str:
    """Return /products/{product_id}, not /products/17.

    One metric per product ID would overload Prometheus.
    """
    return getattr(request.scope.get("route"), "path", "unmatched")


def setup_observability(app: FastAPI, service: str, level: str) -> None:
    configure_logging(service, level)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if SAFE_REQUEST_ID.fullmatch(incoming) else str(uuid.uuid4())
        request_id_var.set(request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # The details go to the log. The caller gets a neutral message.
            logger.exception("unhandled error")
            response = JSONResponse({"detail": "Internal server error"}, status_code=500)
        duration = time.perf_counter() - started
        response.headers["x-request-id"] = request_id

        if request.url.path not in QUIET_PATHS:
            route = route_template(request)
            REQUESTS.labels(request.method, route, response.status_code).inc()
            LATENCY.labels(request.method, route).observe(duration)
            logger.info(
                "request",
                extra={
                    "fields": {
                        "method": request.method,
                        "path": request.url.path,
                        "status": response.status_code,
                        "duration_ms": round(duration * 1000, 1),
                    }
                },
            )
        return response

    @app.get("/health/live", include_in_schema=False)
    def live():
        """Is this process able to answer? Checks nothing else on purpose."""
        return {"status": "alive"}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
