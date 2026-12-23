"""Backend API: the only service the web page talks to. STARTER (Day 9)."""

import logging
import uuid
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.clients import call, order_client, product_client
from app.config import settings
from app.observability import setup_observability

logger = logging.getLogger("backend-api")
app = FastAPI(title="ShopCloud API")
setup_observability(app, "backend-api", settings.log_level)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.allowed_origins.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

MAX_ID = 2_147_483_647
ProductId = Annotated[int, Path(ge=1, le=MAX_ID)]


class OrderRequest(BaseModel):
    """The customer sends no price. We look it up."""

    product_id: int = Field(ge=1, le=MAX_ID)
    quantity: int = Field(ge=1, le=100)


@app.get("/health/ready", include_in_schema=False)
def ready():
    """Does not check the other services on purpose.

    If it did, one slow service would take every copy of this API offline too.
    """
    return {"status": "ready"}


@app.get("/api/products")
def list_products():
    return call(product_client, "GET", "/products")


@app.get("/api/products/{product_id}")
def get_product(product_id: ProductId):
    return call(product_client, "GET", f"/products/{product_id}")


@app.get("/api/orders/{order_id}")
def get_order(order_id: uuid.UUID):
    return call(order_client, "GET", f"/orders/{order_id}")


@app.post("/api/orders", status_code=201)
def place_order(request: OrderRequest):
    # TODO (Day 9): use call() for each step.
    #   1. Reserve the stock: POST /products/{id}/reserve with {"quantity": ...}
    #      The answer contains the product's name and price.
    #   2. Save the order: POST /orders. Look at OrderIn in the order service.
    #   3. If step 2 fails, give the stock back with POST /products/{id}/release
    #      and still report the original error.
    #   4. What if the release fails as well? The customer must still see the
    #      first error, and somebody must find the lost stock in the logs.
    raise HTTPException(501, "TODO: place_order")
