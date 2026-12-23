# Phase 2 cheat sheet

## Daily commands

| Need | Command |
|---|---|
| Start, stop, check | `automation/bash/shop.sh start`, `stop`, `status` |
| Prove that it works | `automation/bash/smoke-test.sh` |
| Test one service | `cd services/NAME && ../../.venv/bin/python -m pytest -q` |
| Run matching tests only | `python -m pytest -q -k "day10"` |
| Check and format code | `.venv/bin/ruff check services`, `.venv/bin/ruff format services` |
| Follow the logs | `tail -f .run/backend-api.log \| jq` |
| Look into a database | `sudo -u postgres psql -d product_db` |

## Addresses

| Service | Port | Useful paths |
|---|---|---|
| frontend | 3000 | `/` |
| backend-api | 8000 | `/docs`, `/api/products` |
| product-service | 8001 | `/docs`, `/health/ready`, `/metrics` |
| order-service | 8002 | `/docs`, `/health/ready`, `/metrics` |

## Status codes in this project

| Code | Meaning | Where to look |
|---|---|---|
| 201 | Order created | |
| 404 | Product or order does not exist | the request |
| 409 | Not enough stock | normal, not an incident |
| 422 | Input has the wrong form | the request |
| 500 | Unexpected error in this service | this service's log, level ERROR |
| 502 | Another service failed or is stopped | the other service |
| 503 | Not ready | the database |
| 504 | Another service was too slow | the other service: is it frozen or overloaded? |

## Rules for a service that is easy to run

1. Settings come from the environment. No secret in the code.
2. Missing settings stop it at startup.
3. Logs go to standard output, one JSON object per line.
4. Liveness checks only the process. Readiness checks what it cannot work without.
5. Every call to another service has a timeout.
6. Metric labels have few possible values. Never an ID.
