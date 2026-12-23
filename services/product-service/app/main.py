"""Product service: the catalogue and the stock."""

import logging
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text, update
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import DbSession
from app.models import Product
from app.observability import setup_observability

logger = logging.getLogger("product-service")
app = FastAPI(title="Product service")
setup_observability(app, "product-service", settings.log_level)

# The upper limit is the largest number a PostgreSQL integer can hold.
ProductId = Annotated[int, Path(ge=1, le=2_147_483_647)]


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    price_cents: int
    stock: int


class StockChange(BaseModel):
    quantity: int = Field(ge=1, le=100)


@app.get("/health/ready", include_in_schema=False)
def ready(db: DbSession):
    """Can this copy do useful work now? Without its database it cannot."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.warning("database is not reachable")
        raise HTTPException(503, "Database is not reachable") from error
    return {"status": "ready"}


@app.get("/products", response_model=list[ProductOut])
def list_products(db: DbSession):
    return db.scalars(select(Product).order_by(Product.id).limit(100)).all()


@app.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: ProductId, db: DbSession):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(404, "Product not found")
    return product


@app.post("/products/{product_id}/reserve", response_model=ProductOut)
def reserve_stock(product_id: ProductId, change: StockChange, db: DbSession):
    """Take stock for an order.

    Checking and subtracting happen in one SQL statement. With a separate read
    and write, two customers could both buy the last item.
    """
    result = db.execute(
        update(Product)
        .where(Product.id == product_id, Product.stock >= change.quantity)
        .values(stock=Product.stock - change.quantity)
    )
    if result.rowcount == 0:
        get_product(product_id, db)  # raises 404 if the product does not exist
        raise HTTPException(409, "Not enough stock")
    db.commit()
    return get_product(product_id, db)


@app.post("/products/{product_id}/release", response_model=ProductOut)
def release_stock(product_id: ProductId, change: StockChange, db: DbSession):
    """Give stock back when an order could not be completed."""
    db.execute(
        update(Product)
        .where(Product.id == product_id)
        .values(stock=Product.stock + change.quantity)
    )
    db.commit()
    return get_product(product_id, db)
