#!/usr/bin/env bash
# Report whether this machine is ready for Phase 1. Changes nothing.
# Exit codes: 0 = ready, 1 = something required is missing.
set -euo pipefail

readonly REQUIRED_TOOLS=(git curl jq dig nc ss lsof openssl python3 shellcheck tree gh)
readonly MIN_DISK_GB=20
readonly RECOMMENDED_RAM_GB=15   # a "16 GB" laptop reports slightly less
failures=0

pass() { printf '[PASS] %s\n' "$1"; }
warn() { printf '[WARN] %s\n' "$1"; }
fail() { printf '[FAIL] %s\n' "$1"; failures=$((failures + 1)); }

check_tools() {
  local tool
  for tool in "${REQUIRED_TOOLS[@]}"; do
    if command -v "$tool" >/dev/null 2>&1; then
      pass "$tool is installed"
    else
      fail "$tool is missing"
    fi
  done
}

check_git_identity() {
  local key
  for key in user.name user.email; do
    if [[ -n "$(git config --get "$key" 2>/dev/null || true)" ]]; then
      pass "git $key is set"
    else
      fail "git $key is not set (git config --global $key \"...\")"
    fi
  done
}

check_disk() {
  local free_gb
  free_gb="$(df -Pk "$HOME" | awk 'NR == 2 { print int($4 / 1024 / 1024) }')"
  if (( free_gb >= MIN_DISK_GB )); then
    pass "disk: ${free_gb} GB free"
  else
    fail "disk: ${free_gb} GB free, need ${MIN_DISK_GB} GB"
  fi
}

check_memory() {
  local ram_gb
  ram_gb="$(awk '/^MemTotal:/ { print int($2 / 1024 / 1024) }' /proc/meminfo)"
  if (( ram_gb >= RECOMMENDED_RAM_GB )); then
    pass "memory: ${ram_gb} GB"
  else
    warn "memory: ${ram_gb} GB. Enough for Phase 1; Kubernetes phases want 16 GB"
  fi
}

main() {
  check_tools
  check_git_identity
  check_disk
  check_memory
  if (( failures > 0 )); then
    printf '\nNot ready: %d check(s) failed.\n' "$failures"
    return 1
  fi
  printf '\nReady for Phase 1.\n'
}

main "$@"
