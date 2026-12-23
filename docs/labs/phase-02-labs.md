# Phase 2 labs

Spend 10 minutes investigating before you open a hint.

## Day 6: Python, PostgreSQL and a first API

**Part A: get the Phase 2 files.** Your trainer gives you `TRAINER`. Commit your own work first.

```bash
cd ~/shopcloud/ecommerce-platform
git switch main && git pull
git switch -c chore/phase-2-start
git remote add upstream https://github.com/TRAINER/ecommerce-platform.git
git fetch upstream
git checkout upstream/main -- services docs README.md .gitignore .pre-commit-config.yaml \
  pyproject.toml requirements-dev.txt \
  automation/bash/{setup-database,shop,smoke-test}.sh
git status
git commit -m "chore: add phase 2 starter files"
```

This copies only the listed paths. Your Phase 1 scripts stay as they are. Merge it through a pull request.

**Part B: install.**

```bash
sudo apt-get update && sudo apt-get install -y postgresql
sudo service postgresql start
python3 -m venv .venv
.venv/bin/pip install -r services/product-service/requirements.txt \
  -r services/order-service/requirements.txt \
  -r services/backend-api/requirements.txt -r requirements-dev.txt
.venv/bin/pre-commit --version || .venv/bin/pip install pre-commit==4.7.0
```

One environment for all services is convenient on a laptop. In Phase 3 each service gets its own.

**Part C: your first API.** Create `~/hello.py`:

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()


@app.get("/greet/{name}")
def greet(name: Annotated[str, Path(max_length=20)]):
    return {"message": f"Hello {name}"}
```

```bash
.venv/bin/python -m uvicorn hello:app --app-dir ~ --reload --port 8080
```

Open `http://localhost:8080/docs`. Then, without looking anything up in the services:

1. Call `/greet/` with a name of 21 letters. Which status do you get, and who wrote that check?
2. Add `GET /add?a=2&b=3` that returns `{"sum": 5}`. What happens with `a=two`?
3. Add `GET /age/{years}` that answers 404 for ages above 150. Use `HTTPException`.

## Day 7: the product service

**Part A: create the databases.**

```bash
cat automation/bash/setup-database.sh      # read it before you run it
automation/bash/setup-database.sh
ls -l services/product-service/.env
cd services/product-service
../../.venv/bin/python -m app.init_db
../../.venv/bin/python -m app.init_db      # what is different the second time?
```

Why does the script send the password on standard input? Why are the permissions of `.env` `-rw-------`?

**Part B: run it.**

```bash
../../.venv/bin/python -m uvicorn app.main:app --port 8001 --no-access-log
```

In a second terminal, predict each status **before** you run the command:

```bash
curl -i localhost:8001/products/1
curl -i localhost:8001/products/999
curl -i localhost:8001/products/abc
curl -i -X POST localhost:8001/products/6/reserve -H 'Content-Type: application/json' -d '{"quantity": 3}'
curl -i -X POST localhost:8001/products/6/reserve -H 'Content-Type: application/json' -d '{"quantity": 3}'
```

**Part C: look into the database.**

```bash
sudo -u postgres psql -d product_db -c 'SELECT id, name, stock FROM products ORDER BY id'
sudo -u postgres psql -d product_db -c 'UPDATE products SET stock = -1 WHERE id = 6'
```

The second command must fail. Which line in `models.py` caused that?

**Part D: the unsafe version.** On paper, write `reserve_stock` as two steps: read the stock, then write the new value. Draw a timeline with two customers and one item left. Where does it go wrong?

**Part E: run the tests** and read `test_products.py`: `../../.venv/bin/python -m pytest -q`. Expected: `16 passed`.

## Day 8: the order service

Work on the branch `feature/order-service`.

```bash
cd services/order-service
../../.venv/bin/python -m app.init_db
../../.venv/bin/python -m pytest -q
```

Expected at the start: `9 failed, 1 passed`. Read each failure before you write code.

Complete TODO 1, 2 and 3 in `app/main.py`. The product service shows you every technique you need.

```bash
../../.venv/bin/python -m pytest -q -k "not day10"     # expected: 8 passed
```

<details><summary>Hint for TODO 2</summary>

`order_in.model_dump()` turns the input into a dictionary, and `Order(**dictionary, total_cents=...)` creates the row. Three steps then remain: add, commit, return.
</details>

**Think:** the customer's browser knows the price. Why do we not let it send the total?

## Day 9: connect everything

Work on the branch `feature/place-order`.

1. Read `backend-api/app/clients.py`. Write down what the caller receives when the other service answers 404, answers 500, is stopped, or is frozen.
2. Complete `place_order` in `backend-api/app/main.py`.
   ```bash
   cd services/backend-api
   ../../.venv/bin/python -m pytest -q       # start: 6 failed, 5 passed. Goal: 11 passed
   ```
3. Run the whole shop from the repository root:
   ```bash
   automation/bash/shop.sh start
   automation/bash/smoke-test.sh
   ```
4. Open `http://localhost:3000` and buy something. Then try to buy 50 headphones.
5. Open the browser's developer tools (F12), then *Network*. Buy again. Find the request, its body and its status.

**Race test:** 20 customers want one of the last webcams.

```bash
curl -s localhost:8000/api/products/6 | jq .stock
seq 20 | xargs -P20 -I{} curl -s -o /dev/null -w '%{http_code}\n' \
  -H 'Content-Type: application/json' -d '{"product_id": 6, "quantity": 1}' \
  localhost:8000/api/orders | sort | uniq -c
```

The number of `201` answers must equal the stock before the test. Is it so for you?

<details><summary>Hint: the stock is not released</summary>

`call()` raises `HTTPException` when something fails. Catch it, release the stock, then use `raise` alone to pass on the original error.
</details>

## Day 10: health, metrics, logs and failures

**Part A:** complete TODO 4 and 5 in the order service. Goal: `10 passed`. Restart the shop.

**Part B: metrics.**

```bash
curl -s localhost:8002/metrics | grep -E '^(orders_created|http_requests)_total'
```

Buy something and run it again. Then restart the order service and look once more. The counter is back at the start. Why is that not a problem for Prometheus? Write down your guess; we check it in Phase 10.

**Part C: follow one order.**

```bash
curl -s -H 'X-Request-ID: my-order-1' -H 'Content-Type: application/json' \
  -d '{"product_id": 2, "quantity": 1}' localhost:8000/api/orders | jq
grep -h my-order-1 .run/*.log | jq -c '[.service, .message, .path, .status, .duration_ms]'
```

**Part D: break it.** Fill in the table. Write your prediction before each test.

| Failure | Command | Status of an order | Stock afterwards | Which log shows the cause? |
|---|---|---|---|---|
| Order service stopped | `kill "$(cat .run/order-service.pid)"` | | | |
| Order service frozen | `kill -STOP "$(cat .run/order-service.pid)"` | | | |
| Database stopped | `sudo service postgresql stop` | | | |

Repair after each test: `automation/bash/shop.sh start`, `kill -CONT "$(cat .run/order-service.pid)"`, `sudo service postgresql start`.

While the database is stopped, compare:

```bash
for url in 8001/health/live 8001/health/ready 8000/health/ready; do
  curl -s -o /dev/null -w "%{http_code} $url\n" "localhost:$url"
done
```

**Part E: find the weakness.** Do this for the frozen order service:

1. Note the number of orders: `sudo -u postgres psql -d order_db -c 'SELECT count(*) FROM orders'`
2. Freeze the service, place an order, wait for the error, then continue the service with `-CONT`.
3. Count the orders again and check the stock.

The customer saw an error and the stock was returned. Was the order saved? Discuss with your partner how a real shop could prevent this.

**Finish:** `automation/bash/shop.sh stop`, then open your pull requests.
