#!/usr/bin/env bash
# Create or remove the broken "shop server" for Day 2.
# Usage: day2-lab.sh start|reset
# Do not read the start section before you finish the lab: it lists the faults.
set -euo pipefail

readonly LAB_DIR="$HOME/shopcloud-lab"
readonly MARKER="$LAB_DIR/.shopcloud-day2-lab"
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SOURCE_DIR

start_lab() {
  if [[ -e "$LAB_DIR" ]]; then
    echo "$LAB_DIR already exists. Run: $0 reset" >&2
    exit 1
  fi
  mkdir -p "$LAB_DIR"/{app,config,logs}
  touch "$MARKER"
  cp "$SOURCE_DIR/shop_stub.py" "$LAB_DIR/app/"

  printf 'SHOP_PORT=8081\n' > "$LAB_DIR/config/app.env"
  printf 'DB_PASSWORD=training-only-value\n' > "$LAB_DIR/config/db.env"

  cat > "$LAB_DIR/start-shop.sh" <<'SCRIPT'
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source config/app.env
exec python3 app/shop_stub.py --port "$SHOP_PORT"
SCRIPT

  # 600 log lines. Every 40th request fails; /orders is the unhealthy path.
  awk 'BEGIN {
    for (i = 1; i <= 600; i++) {
      path = (i % 4 == 0) ? "/orders" : "/products"
      status = (i % 40 == 0) ? 500 : 200
      printf "2026-01-05T10:%02d:%02dZ 10.0.0.%d GET %s %d %dms\n",
        int(i / 60), i % 60, i % 7 + 1, path, status, 20 + i % 90
    }
  }' > "$LAB_DIR/logs/access.log"

  chmod 644 "$LAB_DIR/start-shop.sh"
  chmod 000 "$LAB_DIR/config/app.env"
  chmod 666 "$LAB_DIR/config/db.env"
  nohup python3 "$LAB_DIR/app/shop_stub.py" --port 8081 \
    > "$LAB_DIR/logs/old-shop.log" 2>&1 < /dev/null &
  echo "$!" > "$LAB_DIR/.pid"
  echo "Lab ready in $LAB_DIR. The shop will not start. Find out why."
}

reset_lab() {
  if [[ ! -e "$LAB_DIR" ]]; then
    echo "Nothing to reset."
    return
  fi
  # Delete only a folder this script made.
  if [[ ! -f "$MARKER" ]]; then
    echo "$LAB_DIR was not created by this script. Not touching it." >&2
    exit 1
  fi
  local pid=""
  [[ -f "$LAB_DIR/.pid" ]] && pid="$(cat "$LAB_DIR/.pid")"
  # The number may have been reused, so confirm it is still our process.
  local command_line=""
  [[ -n "$pid" ]] && command_line="$(ps -p "$pid" -o args= 2>/dev/null || true)"
  if [[ "$command_line" == *"$LAB_DIR/app/shop_stub.py"* ]]; then
    kill "$pid"
  fi
  rm -rf -- "$LAB_DIR"
  echo "Lab removed."
}

case "${1:-}" in
  start) start_lab ;;
  reset) reset_lab ;;
  *) echo "Usage: $0 start|reset" >&2; exit 64 ;;
esac
