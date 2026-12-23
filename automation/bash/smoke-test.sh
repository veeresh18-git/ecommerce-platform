#!/usr/bin/env bash
# Prove that the whole shop works: buy one product and read the order back.
# Usage: smoke-test.sh [API_URL]       later phases pass a different address
set -euo pipefail

readonly API="${1:-http://localhost:8000}"

fail() { echo "[FAIL] $1" >&2; exit 1; }
api() { curl --silent --show-error --fail-with-body --max-time 10 "$@"; }

product="$(api "$API/api/products" | jq -e '[.[] | select(.stock > 0)][0]')" \
  || fail "no product in stock at $API"
id="$(jq -r .id <<< "$product")"
price="$(jq -r .price_cents <<< "$product")"
stock="$(jq -r .stock <<< "$product")"
echo "[PASS] catalogue: product $id has $stock in stock"

order="$(api -H 'Content-Type: application/json' \
  -d "{\"product_id\": $id, \"quantity\": 1}" "$API/api/orders")" || fail "order rejected: $order"
order_id="$(jq -r .id <<< "$order")"
[[ "$(jq -r .total_cents <<< "$order")" == "$price" ]] || fail "wrong total: $order"
echo "[PASS] order $order_id placed for $price cents"

saved="$(api "$API/api/orders/$order_id")" || fail "order cannot be read back"
[[ "$(jq -r .product_id <<< "$saved")" == "$id" ]] || fail "saved order is different: $saved"
echo "[PASS] order can be read back"

now="$(api "$API/api/products/$id" | jq -r .stock)"
(( now < stock )) || fail "stock did not go down (before $stock, now $now)"
echo "[PASS] stock went from $stock to $now"
