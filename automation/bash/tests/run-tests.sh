#!/usr/bin/env bash
# Tests for the Phase 1 scripts. No internet and no sudo needed.
# Usage: run-tests.sh [net-check|setup]     no argument runs both
set -uo pipefail

TEST_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(dirname "$TEST_DIR")"
STUB="$SCRIPTS/../../docs/labs/phase-01-files/shop_stub.py"
WORK="$(mktemp -d)"
passed=0
failed=0
server_pids=()

cleanup() {
  local pid
  for pid in "${server_pids[@]}"; do kill "$pid" 2>/dev/null; done
  rm -rf -- "$WORK"
}
trap cleanup EXIT

# expect NAME EXPECTED_EXIT_CODE EXPECTED_TEXT COMMAND...
expect() {
  local name="$1" want_code="$2" want_text="$3" output code
  shift 3
  output="$("$@" 2>&1)"
  code=$?
  if [[ "$code" == "$want_code" && "$output" == *"$want_text"* ]]; then
    printf 'ok      %s\n' "$name"
    passed=$((passed + 1))
  else
    printf 'NOT OK  %s\n        wanted exit %s and text "%s"\n        got exit %s: %s\n' \
      "$name" "$want_code" "$want_text" "$code" "${output//$'\n'/ | }"
    failed=$((failed + 1))
  fi
}

free_port() {
  python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

start_stub() { # PORT [EXTRA OPTION]
  python3 "$STUB" --port "$@" >/dev/null 2>&1 &
  server_pids+=("$!")
  local _
  for _ in {1..50}; do
    nc -z 127.0.0.1 "$1" 2>/dev/null && return
    sleep 0.1
  done
  echo "Test server did not start on port $1" >&2
  exit 1
}

test_net_check() {
  local script="$SCRIPTS/net-check.sh" good bad closed
  good="$(free_port)"; start_stub "$good"
  bad="$(free_port)"; start_stub "$bad" --unhealthy
  closed="$(free_port)"
  expect "no arguments shows usage"        64 "Usage"       bash "$script"
  expect "unsafe host is rejected"         64 "Usage"       bash "$script" 'a;id' 80
  expect "port 70000 is rejected"          64 "Usage"       bash "$script" localhost 70000
  expect "unknown name fails at DNS"       2  "[FAIL] DNS"  bash "$script" no-such-host.invalid 80
  expect "closed port fails at TCP"        3  "[FAIL] TCP"  bash "$script" 127.0.0.1 "$closed"
  expect "healthy service passes"          0  "[PASS] HTTP" bash "$script" 127.0.0.1 "$good"
  expect "status 503 fails at HTTP"        5  "[FAIL] HTTP" bash "$script" 127.0.0.1 "$bad"
}

test_setup() {
  local script="$SCRIPTS/setup-workstation.sh" bin="$WORK/bin"
  mkdir -p "$bin"
  # Fake commands: nothing on this machine is really installed or changed.
  cat > "$bin/dpkg-query" <<'FAKE'
#!/usr/bin/env bash
package="${!#}"
[[ " ${FAKE_MISSING:-} " == *" $package "* ]] && exit 1
printf 'install ok installed'
FAKE
  cat > "$bin/sudo" <<'FAKE'
#!/usr/bin/env bash
echo "SUDO-CALLED $*"
FAKE
  cat > "$bin/apt-get" <<'FAKE'
#!/usr/bin/env bash
echo "APT-CALLED $*"
FAKE
  chmod +x "$bin"/*
  printf 'ID=ubuntu\nID_LIKE=debian\n' > "$WORK/ubuntu"
  printf 'ID=fedora\n' > "$WORK/fedora"

  local fake=(env "PATH=$bin:$PATH" "OS_RELEASE_FILE=$WORK/ubuntu")
  expect "unknown option shows usage"      64 "Usage" "${fake[@]}" bash "$script" --wrong
  expect "unsupported system is refused"   1  "supported" \
    env "PATH=$bin:$PATH" "OS_RELEASE_FILE=$WORK/fedora" bash "$script"
  expect "second run changes nothing"      0  "already installed" "${fake[@]}" bash "$script"
  expect "dry run only prints"             0  "[DRY-RUN] sudo apt-get install -y jq tree" \
    "${fake[@]}" "FAKE_MISSING=jq tree" bash "$script" --dry-run
  expect "installs only what is missing"   0  "SUDO-CALLED apt-get install -y jq tree" \
    "${fake[@]}" "FAKE_MISSING=jq tree" bash "$script"
}

case "${1:-all}" in
  net-check) test_net_check ;;
  setup) test_setup ;;
  all) test_net_check; test_setup ;;
  *) echo "Usage: $0 [net-check|setup]" >&2; exit 64 ;;
esac

printf '\n%d passed, %d failed\n' "$passed" "$failed"
(( failed == 0 ))
