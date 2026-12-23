import io
import json
import logging

import pytest

from app import init_db
from app.database import Base, engine
from app.observability import JsonFormatter


@pytest.fixture
def shop(client, capsys):
    init_db.main()
    capsys.readouterr()
    return client


def test_lists_sample_products(shop):
    products = shop.get("/products").json()
    assert len(products) == 6
    assert products[0]["name"] == "Mechanical keyboard"


def test_sample_data_is_added_only_once(shop):
    init_db.main()
    assert len(shop.get("/products").json()) == 6


@pytest.mark.parametrize("product_id, status", [(999, 404), (0, 422), (99999999999, 422)])
def test_wrong_product_id(shop, product_id, status):
    assert shop.get(f"/products/{product_id}").status_code == status


def test_reserve_and_release_change_the_stock(shop):
    assert shop.post("/products/6/reserve", json={"quantity": 2}).json()["stock"] == 3
    assert shop.post("/products/6/release", json={"quantity": 2}).json()["stock"] == 5


def test_cannot_reserve_more_than_the_stock(shop):
    response = shop.post("/products/6/reserve", json={"quantity": 6})
    assert response.status_code == 409
    assert shop.get("/products/6").json()["stock"] == 5


@pytest.mark.parametrize("quantity", [0, -1, 101, "many"])
def test_rejects_a_wrong_quantity(shop, quantity):
    assert shop.post("/products/1/reserve", json={"quantity": quantity}).status_code == 422


def test_health_checks(shop):
    assert shop.get("/health/live").status_code == 200
    assert shop.get("/health/ready").status_code == 200


def test_not_ready_without_database(shop, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    def broken(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(Session, "execute", broken)
    assert shop.get("/health/ready").status_code == 503
    assert shop.get("/health/live").status_code == 200


def test_metrics_use_the_route_template(shop):
    shop.get("/products/1")
    text = shop.get("/metrics").text
    assert 'route="/products/{product_id}"' in text
    assert 'route="/products/1"' not in text
    assert 'route="/health/live"' not in text


def test_keeps_a_valid_request_id_and_replaces_a_bad_one(shop):
    good = shop.get("/products", headers={"X-Request-ID": "abc-123"})
    bad = shop.get("/products", headers={"X-Request-ID": "not valid!"})
    assert good.headers["x-request-id"] == "abc-123"
    assert bad.headers["x-request-id"] != "not valid!"


def test_unexpected_error_hides_details(shop):
    """The caller learns nothing about our tables. The log has everything."""
    Base.metadata.drop_all(engine)
    log = io.StringIO()
    handler = next(
        h for h in logging.getLogger().handlers if isinstance(h.formatter, JsonFormatter)
    )
    original = handler.setStream(log)
    try:
        response = shop.get("/products", headers={"X-Request-ID": "find-me"})
    finally:
        handler.setStream(original)

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    entries = [json.loads(line) for line in log.getvalue().splitlines()]
    error = next(entry for entry in entries if entry["level"] == "ERROR")
    assert error["request_id"] == "find-me"
    assert "no such table" in error["exception"]
