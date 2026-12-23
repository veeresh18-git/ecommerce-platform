#!/usr/bin/env bash
# Create one PostgreSQL user and database per service, and write the .env files.
# Safe to run again: existing passwords and data are kept.
# Needs PostgreSQL running on this machine, and sudo.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly ROOT
umask 077   # new files are readable only by you

setup_service() {
  local service="$1" role="$2" database="$3"
  local env_file="$ROOT/services/$service/.env" password
  if [[ -f "$env_file" ]]; then
    password="$(sed -nE 's|^DATABASE_URL=[^:]+://[^:]+:([0-9a-f]+)@.*|\1|p' "$env_file")"
    if [[ -z "$password" ]]; then
      echo "Cannot read a password from $env_file. Move that file away and try again." >&2
      return 1
    fi
  else
    password="$(openssl rand -hex 24)"
  fi

  # The SQL arrives on standard input. As an argument, the password would be
  # visible to every user in the process list.
  (cd / && sudo -u postgres psql --quiet --no-psqlrc --set=ON_ERROR_STOP=1) <<SQL
\set role $role
\set database $database
\set password $password
SELECT format('CREATE ROLE %I LOGIN', :'role')
  WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'role') \gexec
ALTER ROLE :"role" PASSWORD :'password';
SELECT format('CREATE DATABASE %I OWNER %I', :'database', :'role')
  WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = :'database') \gexec
REVOKE CONNECT ON DATABASE :"database" FROM PUBLIC;
SQL

  if [[ ! -f "$env_file" ]]; then
    printf 'DATABASE_URL=postgresql+psycopg://%s:%s@127.0.0.1:5432/%s?connect_timeout=3\nLOG_LEVEL=INFO\n' \
      "$role" "$password" "$database" > "$env_file"
  fi
  echo "$service: database $database is ready"
}

setup_service product-service product_service product_db
setup_service order-service order_service order_db
