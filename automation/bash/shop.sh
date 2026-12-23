#!/usr/bin/env bash
# Run the shop on this machine without containers.
# Usage: shop.sh start|stop|status
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly ROOT
readonly RUN_DIR="$ROOT/.run"
readonly PYTHON="$ROOT/.venv/bin/python"
# name:port:health path, in start order
readonly SERVICES=(
  product-service:8001:/health/ready
  order-service:8002:/health/ready
  backend-api:8000:/health/ready
  frontend:3000:/
)

running_pid() { # print the PID if the service is running
  local pid_file="$RUN_DIR/$1.pid" port="$2" pid
  [[ -f "$pid_file" ]] || return 1
  pid="$(cat "$pid_file")"
  # A PID can be reused by another program, so check the command as well.
  [[ "$(ps -p "$pid" -o args= 2>/dev/null)" == *"$PYTHON"*"$port"* ]] || return 1
  echo "$pid"
}

wait_until_healthy() {
  local url="$1" _
  for _ in {1..40}; do
    curl --silent --fail --max-time 5 --output /dev/null "$url" && return
    sleep 0.25
  done
  return 1
}

start_one() {
  local name="$1" port="$2" path="$3" command
  if running_pid "$name" "$port" >/dev/null; then
    echo "$name is already running"
    return
  fi
  if curl --silent --max-time 2 --output /dev/null "http://127.0.0.1:$port/"; then
    echo "Port $port is used by another program. See: ss -ltnp | grep $port" >&2
    return 1
  fi
  if [[ "$name" == frontend ]]; then
    command=("$PYTHON" -m http.server "$port" --bind 127.0.0.1)
  else
    command=("$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port "$port" --no-access-log)
  fi
  (
    cd "$ROOT/services/$name"
    nohup "${command[@]}" > "$RUN_DIR/$name.log" 2>&1 < /dev/null &
    echo "$!" > "$RUN_DIR/$name.pid"
  )
  if ! wait_until_healthy "http://127.0.0.1:$port$path"; then
    echo "$name did not become healthy. Last lines of .run/$name.log:" >&2
    tail -n 5 "$RUN_DIR/$name.log" >&2
    return 1
  fi
  echo "$name is healthy on port $port"
}

stop_one() {
  local name="$1" port="$2" pid _
  if ! pid="$(running_pid "$name" "$port")"; then
    echo "$name is not running"
    return
  fi
  kill "$pid"
  for _ in {1..40}; do
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.25
  done
  echo "$name stopped"
}

main() {
  local action="${1:-}" entry name port path pid
  case "$action" in
    start | stop | status) ;;
    *) echo "Usage: $0 start|stop|status" >&2; exit 64 ;;
  esac
  mkdir -p "$RUN_DIR"
  if [[ "$action" == start && ! -x "$PYTHON" ]]; then
    echo "No Python environment in .venv. See Day 6 of the lab guide." >&2
    exit 1
  fi
  for entry in "${SERVICES[@]}"; do
    IFS=: read -r name port path <<< "$entry"
    case "$action" in
      start) start_one "$name" "$port" "$path" ;;
      stop) stop_one "$name" "$port" ;;
      status)
        if pid="$(running_pid "$name" "$port")"; then
          echo "$name: running, PID $pid, port $port"
        else
          echo "$name: stopped"
        fi ;;
    esac
  done
  if [[ "$action" == start ]]; then echo "Open http://localhost:3000"; fi
}

main "$@"
