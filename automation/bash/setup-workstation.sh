#!/usr/bin/env bash
# STARTER (Day 5): install the Phase 1 tools on Ubuntu or Debian.
# Must be idempotent: a second run changes nothing.
# Usage: setup-workstation.sh [--dry-run]
# Exit codes: 0 success, 1 unsupported system or failed install, 64 wrong usage
set -euo pipefail

# Tests replace this file with a fake one.
readonly OS_RELEASE_FILE="${OS_RELEASE_FILE:-/etc/os-release}"
# shellcheck disable=SC2034  # delete this line once your code uses the value
readonly PACKAGES=(
  bind9-dnsutils ca-certificates curl git iproute2 jq lsof
  netcat-openbsd openssl python3 python3-venv shellcheck tree wget
)
DRY_RUN=false

usage() { echo "Usage: $(basename "$0") [--dry-run]" >&2; exit 64; }

parse_args() {
  # TODO 1: accept no option or --dry-run. Anything else calls usage.
  :
}

require_debian_family() {
  # TODO 2: read ID and ID_LIKE from OS_RELEASE_FILE.
  #         Unless it is ubuntu or debian, say which systems are supported
  #         and return 1.
  :
}

run() {
  # Done for you: print the command in dry-run mode, otherwise run it.
  if [[ "$DRY_RUN" == true ]]; then
    printf '[DRY-RUN] %s\n' "$*"
  else
    "$@"
  fi
}

is_installed() {
  # TODO 3: use dpkg-query to test one package. Why is "command -v" not enough?
  return 1
}

install_packages() {
  # TODO 4: collect only the missing packages into an array.
  #         None missing: print "All packages are already installed".
  #         Otherwise use run to call: sudo apt-get update
  #         and then:                  sudo apt-get install -y PACKAGE...
  echo "[TODO] install packages"; return 1
}

main() {
  parse_args "$@"
  require_debian_family
  install_packages
  echo "Setup finished. Now run check-workstation.sh"
}

main "$@"
