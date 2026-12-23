"""Order service: records orders. STARTER (Days 8 and 10).

Use services/product-service/app/main.py as your example.
"""

import logging
import uuid
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.database import DbSession
from app.observability import setup_observability

logger = logging.getLogger("order-service")
app = FastAPI(title="Order service")
setup_observability(app, "order-service", settings.log_level)

# TODO 4 (Day 10): create a Prometheus Counter named orders_created_total.


class OrderIn(BaseModel):
    product_id: int = Field(ge=1, le=2_147_483_647)
    product_name: str = Field(min_length=1, max_length=100)
    # TODO 1 (Day 8): add unit_price_cents (0 to 10,000,000)
    #                 and quantity (1 to 100).


class OrderOut(OrderIn):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    total_cents: int
    created_at: datetime


@app.get("/health/ready", include_in_schema=False)
def ready(db: DbSession):
    # TODO 5 (Day 10): answer 503 when the database is not reachable.
    return {"status": "ready"}


@app.post("/orders", response_model=OrderOut, status_code=201)
def create_order(order_in: OrderIn, db: DbSession):
    # TODO 2 (Day 8): calculate the total here, save an Order and return it.
    #                 Never accept a total from the caller. Why?
    raise HTTPException(501, "TODO: create_order")


@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: uuid.UUID, db: DbSession):
    # TODO 3 (Day 8): return the order, or 404 when it does not exist.
    raise HTTPException(501, "TODO: get_order")
