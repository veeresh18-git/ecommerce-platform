"""The other services are replaced by fakes, so these tests need no network."""

import json
import uuid

import httpx2
import pytest
from fastapi.testclient import TestClient

from app import main

PRODUCT = {"id": 1, "name": "Wireless mouse", "description": "", "price_cents": 3450, "stock": 5}


class FakeService:
    """Answers with prepared responses and remembers every request."""

    def __init__(self, **answers):
        self.answers = answers
        self.requests = []

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        answer = self.answers[request.url.path.rsplit("/", 1)[-1]]
        if isinstance(answer, Exception):
            raise answer
        status, body = answer
        return httpx2.Response(status, json=body)

    def client(self) -> httpx2.Client:
        return httpx2.Client(base_url="http://fake", transport=httpx2.MockTransport(self.handle))

    def paths(self):
        return [request.url.path for request in self.requests]


@pytest.fixture
def shop(monkeypatch):
    """Return a function that installs the fakes and gives back a test client."""

    def install(products: FakeService, orders: FakeService) -> TestClient:
        monkeypatch.setattr(main, "product_client", products.client())
        monkeypatch.setattr(main, "order_client", orders.client())
        return TestClient(main.app)

    return install


def buy(client, quantity=2):
    return client.post("/api/orders", json={"product_id": 1, "quantity": quantity})


def test_lists_products(shop):
    client = shop(FakeService(products=(200, [PRODUCT])), FakeService())
    assert client.get("/api/products").json() == [PRODUCT]


def test_order_uses_the_price_from_the_product_service(shop):
    orders = FakeService(orders=(201, {"id": "abc"}))
    response = buy(shop(FakeService(reserve=(200, PRODUCT)), orders))
    assert response.status_code == 201
    assert json.loads(orders.requests[0].content) == {
        "product_id": 1,
        "product_name": "Wireless mouse",
        "unit_price_cents": 3450,
        "quantity": 2,
    }


def test_no_order_is_saved_without_stock(shop):
    orders = FakeService()
    response = buy(shop(FakeService(reserve=(409, {"detail": "Not enough stock"})), orders))
    assert response.status_code == 409
    assert response.json()["detail"] == "Not enough stock"
    assert orders.requests == []


@pytest.mark.parametrize(
    "failure, status",
    [
        ((500, {}), 502),
        (httpx2.ConnectError("refused"), 502),
        (httpx2.ReadTimeout("slow"), 504),
    ],
)
def test_stock_is_released_when_the_order_fails(shop, failure, status):
    products = FakeService(reserve=(200, PRODUCT), release=(200, PRODUCT))
    response = buy(shop(products, FakeService(orders=failure)))
    assert response.status_code == status
    assert products.paths() == ["/products/1/reserve", "/products/1/release"]
    assert json.loads(products.requests[1].content) == {"quantity": 2}


def test_first_error_is_reported_when_the_release_fails_too(shop):
    products = FakeService(reserve=(200, PRODUCT), release=(500, {}))
    response = buy(shop(products, FakeService(orders=httpx2.ReadTimeout("slow"))))
    assert response.status_code == 504


def test_request_id_is_passed_on(shop):
    products = FakeService(products=(200, []))
    client = shop(products, FakeService())
    client.get("/api/products", headers={"X-Request-ID": "trace-1"})
    assert products.requests[0].headers["x-request-id"] == "trace-1"


def test_unknown_order_is_404(shop):
    order_id = str(uuid.uuid4())
    orders = FakeService(**{order_id: (404, {"detail": "Order not found"})})
    assert shop(FakeService(), orders).get(f"/api/orders/{order_id}").status_code == 404


def test_stays_ready_when_other_services_are_down(shop):
    client = shop(FakeService(products=httpx2.ConnectError("refused")), FakeService())
    assert client.get("/api/products").status_code == 502
    assert client.get("/health/ready").status_code == 200


def test_only_our_page_may_call_the_api(shop):
    client = shop(FakeService(products=(200, [])), FakeService())
    ours = client.get("/api/products", headers={"Origin": "http://localhost:3000"})
    other = client.get("/api/products", headers={"Origin": "http://evil.example"})
    assert ours.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in other.headers
