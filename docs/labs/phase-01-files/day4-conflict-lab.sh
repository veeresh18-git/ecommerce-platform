#!/usr/bin/env bash
# Create a small practice repository in which two branches conflict.
set -euo pipefail

readonly LAB_DIR="$HOME/shopcloud-conflict"
if [[ -e "$LAB_DIR" ]]; then
  echo "$LAB_DIR already exists. Move or delete it first." >&2
  exit 1
fi

git init --quiet --initial-branch=main "$LAB_DIR"
cd "$LAB_DIR"
# Local to this practice repository only.
git config user.name "ShopCloud Student"
git config user.email "student@example.com"
git config commit.gpgsign false

cat > pricing.py <<'PY'
def order_total(subtotal):
    return subtotal + 5.0
PY
cat > check_merge.py <<'PY'
from pricing import order_total

assert order_total(10.111) == 15.11, "totals must be rounded to 2 decimals"
assert order_total(60) == 60, "orders of 50 or more ship free"
print("Both changes survived the merge")
PY
printf '__pycache__/\n' > .gitignore
git add .
git commit --quiet -m "feat: add order total"

git switch --quiet -c feature/free-shipping
cat > pricing.py <<'PY'
def order_total(subtotal):
    shipping = 0 if subtotal >= 50 else 5.0
    return subtotal + shipping
PY
git commit --quiet -am "feat: free shipping from 50"

git switch --quiet main
cat > pricing.py <<'PY'
def order_total(subtotal):
    return round(subtotal + 5.0, 2)
PY
git commit --quiet -am "fix: round totals to 2 decimals"
echo "Practice repository ready in $LAB_DIR"
