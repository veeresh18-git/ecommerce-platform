#!/usr/bin/env bash
# STARTER (Day 3): test a service layer by layer: DNS, TCP, TLS, HTTP.
# Usage: net-check.sh HOST [PORT]      PORT defaults to 443
# Exit codes: 0 healthy, 2 DNS, 3 TCP, 4 TLS, 5 HTTP, 64 wrong usage
set -euo pipefail

# shellcheck disable=SC2034  # delete this line once your code uses the value
readonly TIMEOUT_SECONDS=5

usage() { echo "Usage: $(basename "$0") HOST [PORT]" >&2; exit 64; }

validate_input() {
  # Done for you: reject anything that is not a plain host name and port.
  [[ "$1" =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$ ]] || usage
  [[ "$2" =~ ^[0-9]{1,5}$ ]] || usage
  (( 10#$2 >= 1 && 10#$2 <= 65535 )) || usage
}

uses_tls() { [[ "$1" == 443 || "$1" == 8443 ]]; }

check_dns() {
  local host="$1"
  # TODO 1: look the name up with "getent ahosts".
  #         Print "[PASS] DNS ..." or "[FAIL] DNS ..." and return 0 or 1.
  echo "[TODO] DNS check for $host"; return 1
}

check_tcp() {
  local host="$1" port="$2"
  # TODO 2: open a connection with nc. Which options mean "only test" and
  #         "give up after TIMEOUT_SECONDS"?
  echo "[TODO] TCP check for $host:$port"; return 1
}

check_tls() {
  local host="$1" port="$2"
  # TODO 3: use "openssl s_client" to get the certificate and "openssl x509"
  #         to print its end date. Fail if it cannot be verified for this host.
  echo "[TODO] TLS check for $host:$port"; return 1
}

check_http() {
  local url="$1"
  # TODO 4: get only the status code with curl. 200-399 is healthy.
  echo "[TODO] HTTP check for $url"; return 1
}

main() {
  (( $# == 1 || $# == 2 )) || usage
  local host="$1" port="${2:-443}" scheme=http
  validate_input "$host" "$port"

  # TODO 5: call the checks in order. Stop at the first failure and exit with
  #         the code listed at the top. Run the TLS check only for TLS ports.
  if uses_tls "$port"; then scheme=https; fi
  check_dns "$host"
  check_tcp "$host" "$port"
  check_tls "$host" "$port"
  check_http "$scheme://$host:$port/"
}

main "$@"
