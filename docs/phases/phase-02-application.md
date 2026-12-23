# Phase 2: Application

Week 2, days 6-10. Runs on your laptop. Cost: $0.

## Business requirement

The old ShopCloud is one large program. A small change to the catalogue means redeploying everything, and an outage gives no hint about which part failed. Management wants parts that can be deployed alone, orders that never sell stock we do not have, and software that reports its own health.

## Real-world use case

DevOps engineers rarely write the whole application, but they run it, containerise it and get called when it fails. You need to read a service, know its settings, its health checks and its logs, and recognise code that will cause trouble in production.

## Tools and why we use them

- **FastAPI:** little code, checks input for us, and creates API documentation at `/docs`.
- **PostgreSQL 18:** dependable, common in companies, and safe when many customers buy at once.
- **SQLAlchemy:** sends values separately from SQL, which prevents SQL injection.
- **pydantic-settings:** reads configuration from the environment and stops at startup if something is missing.
- **httpx2:** HTTP client with timeouts. It continues the well-known `httpx` library.
- **prometheus-client:** publishes numbers for Prometheus in Phase 10.
- **pytest, ruff:** tests, and one tool for style and common mistakes.

## Architecture

```
Browser :3000  frontend (HTML, CSS, JavaScript)
   |
   v
backend-api :8000        the only service the browser calls
   |             |
   v             v
product :8001   order :8002
   |             |
product_db      order_db      one PostgreSQL server, separate users
```

Placing an order:

1. `backend-api` asks `product-service` to **reserve** stock. The answer includes the price.
2. `backend-api` asks `order-service` to **save** the order.
3. If step 2 fails, `backend-api` asks `product-service` to **release** the stock.

This is a simple form of the saga pattern: with two databases there is no shared transaction, so we undo the first step ourselves.

**Kept simple on purpose:** there is no login, payment or shopping cart. The product and order services trust their callers, so only `backend-api` may be reachable from outside. We enforce that with networking in Phases 3 and 5.

## Prerequisites

- Phase 1 finished and merged.
- Ubuntu 26.04, which includes Python 3.14 and PostgreSQL 18.
- Ports 3000, 5432, 8000, 8001 and 8002 free.

## Repository structure for this phase

```
pyproject.toml                 settings for ruff
requirements-dev.txt           pytest, ruff
services/
  product-service/             given: your worked example
    app/
      main.py                  the endpoints
      models.py                the table
      database.py  config.py   connection and settings
      init_db.py               creates tables and sample products
      observability.py         logs, request IDs, metrics, liveness
    tests/
    requirements.in            what we chose
    requirements.txt           exact versions of everything
    .env.example
  order-service/               you finish this on Days 8 and 10
  backend-api/                 you finish this on Day 9
    app/clients.py             given: calls to other services
  frontend/                    given
automation/bash/
  setup-database.sh            given: users, databases, .env files
  shop.sh                      given: start, stop, status
  smoke-test.sh                given: buys one product
```

## Hands-on tasks and commands

All tasks, commands and expected results are in the [lab guide](../labs/phase-02-labs.md):

1. Day 6: set up Python and PostgreSQL, write a first API.
2. Day 7: run and explore the product service.
3. Day 8: write the order service.
4. Day 9: connect everything in the backend API and use the web page.
5. Day 10: readiness, metrics, logs, and controlled failures.

## Configuration files explained

**`.env`** holds local settings, including a random database password. Git ignores it. `.env.example` shows the names without the real values. In Kubernetes the same variables come from ConfigMaps and Secrets, and the code does not change.

**`requirements.in` and `requirements.txt`**: we write the first by hand. The second lists every indirect dependency at an exact version, so everyone installs the same code. To change a version, edit `requirements.in` and run the command shown at the top of `requirements.txt`.

**`pyproject.toml`**: settings for `ruff`. The same rules run in pre-commit and, from Phase 4, in the pipeline.

## Code explained

### Reserving stock: `product-service/app/main.py`

```python
update(Product)
.where(Product.id == product_id, Product.stock >= change.quantity)
.values(stock=Product.stock - change.quantity)
```

One SQL statement checks and subtracts. PostgreSQL lets only one transaction change a row at a time, so the second buyer sees the new stock. If we read the stock first and wrote it later, two customers could both read "1 left" and both buy it. `rowcount == 0` means the product does not exist or the stock is too low.

### Configuration: `config.py`

```python
database_url: SecretStr
log_level: str = "INFO"
```

`database_url` has no default, so a missing value stops the service at startup, not at the first customer. `SecretStr` prints as `**********`.

### Liveness and readiness

- `/health/live`: is the process able to answer? It checks nothing else. If it checked the database, Kubernetes would restart healthy services during a database outage, which makes things worse.
- `/health/ready`: should this copy receive traffic? The product and order services need their database, so they check it.
- `backend-api` does not check the other services. Otherwise one failing service would take the whole API offline, including the parts that still work.

### Metrics: `observability.py`

```python
REQUESTS.labels(request.method, route, response.status_code).inc()
```

`route` is `/products/{product_id}`, not `/products/17`. Each different label value creates a new time series, and one per product or order would overload Prometheus. The bucket at `0.3` lets us measure our target of 95% within 300 ms.

### Request IDs

`backend-api` creates an ID for each request and sends it on in the `X-Request-ID` header. Every service writes it to its log, so one search shows the whole path of an order. IDs from outside are accepted only if they match a safe pattern.

### Calling other services: `clients.py`

- Every call has a timeout. Without one, a frozen service would slowly block every caller.
- 404 and 409 are normal answers and pass through to the customer.
- 502 means the other service failed. 504 means it did not answer in time. The difference saves time in an incident.

### The web page: `app.js`

Product text is inserted with `textContent`, never `innerHTML`, so text from the database cannot run as code in the browser.

## Expected output

```
$ automation/bash/shop.sh start
product-service is healthy on port 8001
order-service is healthy on port 8002
backend-api is healthy on port 8000
frontend is healthy on port 3000
Open http://localhost:3000

$ automation/bash/smoke-test.sh
[PASS] catalogue: product 1 has 25 in stock
[PASS] order 8fd22e29-6584-4fdd-b2f6-7c7381a6f5ba placed for 7900 cents
[PASS] order can be read back
[PASS] stock went from 25 to 24
```

## Validation

```bash
for service in product-service order-service backend-api; do
  (cd "services/$service" && ../../.venv/bin/python -m pytest -q)
done                                  # 16, 10 and 11 passed
.venv/bin/ruff check services
automation/bash/shop.sh start && automation/bash/smoke-test.sh
git status --short                    # no .env file may appear
```

## Common errors

- **`database_url Field required`**: there is no `.env` in the service folder. Run `setup-database.sh`.
- **`connection refused` on port 5432**: PostgreSQL is not running. Run `sudo service postgresql start`.
- **`password authentication failed`**: `.env` and the database disagree. Run `setup-database.sh` again; it sets the password from `.env`.
- **`relation "products" does not exist`**: the tables are missing. Run `python -m app.init_db` in that service.
- **`Port 8001 is used by another program`**: find it with `ss -ltnp | grep 8001`.
- **`No module named app`**: you are in the wrong folder. Run tests from inside the service folder, with `python -m pytest`.
- **The page says the shop cannot be reached**: `backend-api` is not running, or you opened `127.0.0.1:3000`. Use `localhost:3000`, because the API allows only that address.
- **Code changes have no effect**: `shop.sh` does not reload. Stop and start it.

## Interview questions

See [Phase 2 interview questions](../interview/phase-02-interview.md).

## Assignment

Due before Day 11. Submit one pull request.

1. Add an optional search to `product-service`: `GET /products?search=mouse` returns products whose name contains the text, ignoring upper and lower case. Limit the text to 50 characters.
2. Pass it through `backend-api` as `GET /api/products?search=mouse`.
3. Add tests: a match, no match, different letter case, text that is too long, and the text `%`. What should `%` find?
4. In the pull request, explain why your search is safe from SQL injection.

Marking (20 points): correct search 7, backend 4, tests 5, explanation 4.

## Trainer demonstration checklist

- [ ] Show the automatic documentation at `localhost:8001/docs`
- [ ] Place an order on the web page and follow its request ID through three logs
- [ ] Run 20 buyers against 5 webcams
- [ ] Stop the order service and show that the stock is returned
- [ ] Stop the database and compare liveness with readiness
- [ ] Freeze the order service and show the limit of our design

## Definition of Done

- [ ] All 37 tests pass
- [ ] `smoke-test.sh` passes
- [ ] You placed an order on the web page
- [ ] You can follow one order through the logs by its request ID
- [ ] You can explain when each service returns 404, 409, 502, 503 and 504
- [ ] No `.env` file is in Git
- [ ] Your work is merged through reviewed pull requests
- [ ] Quiz score of 8 out of 10 or more
