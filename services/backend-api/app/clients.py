"""Calls to the other services, with timeouts and clear errors."""

import logging

import httpx2
from fastapi import HTTPException

from app.config import settings
from app.observability import request_id_var

logger = logging.getLogger("clients")

# One client per service keeps connections open and reuses them.
product_client = httpx2.Client(
    base_url=settings.product_service_url, timeout=settings.timeout_seconds
)
order_client = httpx2.Client(base_url=settings.order_service_url, timeout=settings.timeout_seconds)


def call(client: httpx2.Client, method: str, path: str, json: dict | None = None):
    """Call another service and return its JSON answer.

    404 and 409 are answers for the customer, so they pass through.
    No answer in time becomes 504. Everything else becomes 502.
    """
    upstream = {"upstream": str(client.base_url)}
    try:
        response = client.request(
            method,
            path,
            json=json,
            # The same ID in every service lets us follow one order in the logs.
            headers={"X-Request-ID": request_id_var.get()},
        )
    except httpx2.TimeoutException as error:
        logger.error("service timed out", extra={"fields": upstream})
        raise HTTPException(504, "A service did not answer in time") from error
    except httpx2.RequestError as error:
        logger.error("service unreachable", extra={"fields": upstream})
        raise HTTPException(502, "A service is not available") from error

    if response.status_code in (404, 409):
        raise HTTPException(response.status_code, response.json()["detail"])
    if response.is_error:
        fields = upstream | {"status": response.status_code}
        logger.error("service returned an error", extra={"fields": fields})
        raise HTTPException(502, "A service returned an error")
    return response.json()
