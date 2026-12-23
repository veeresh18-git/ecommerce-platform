import uuid

import pytest
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

ORDER = {
    "product_id": 1,
    "product_name": "Wireless mouse",
    "unit_price_cents": 3450,
    "quantity": 3,
}


def order_count(client):
    for line in client.get("/metrics").text.splitlines():
        if line.startswith("orders_created_total "):
            return float(line.split()[1])
    return None


def test_creates_an_order_and_calculates_the_total(client):
    response = client.post("/orders", json=ORDER)
    assert response.status_code == 201
    assert response.json()["total_cents"] == 10350


def test_ignores_a_total_sent_by_the_caller(client):
    response = client.post("/orders", json=ORDER | {"total_cents": 1})
    assert response.status_code == 201
    assert response.json()["total_cents"] == 10350


def test_reads_an_order_back(client):
    response = client.post("/orders", json=ORDER)
    assert response.status_code == 201
    found = client.get(f"/orders/{response.json()['id']}")
    assert found.status_code == 200
    assert found.json()["product_name"] == "Wireless mouse"


def test_unknown_order_is_404(client):
    assert client.get(f"/orders/{uuid.uuid4()}").status_code == 404


@pytest.mark.parametrize(
    "change", [{"quantity": 0}, {"quantity": 101}, {"unit_price_cents": -1}, {"product_name": ""}]
)
def test_rejects_wrong_input(client, change):
    assert client.post("/orders", json=ORDER | change).status_code == 422


def test_day10_counts_created_orders(client):
    before = order_count(client)
    assert before is not None, "orders_created_total is missing from /metrics"
    client.post("/orders", json=ORDER)
    client.post("/orders", json=ORDER | {"quantity": 0})  # rejected, must not count
    assert order_count(client) == before + 1


def test_day10_not_ready_without_database(client, monkeypatch):
    assert client.get("/health/ready").status_code == 200

    def broken(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(Session, "execute", broken)
    assert client.get("/health/ready").status_code == 503
    assert client.get("/health/live").status_code == 200
