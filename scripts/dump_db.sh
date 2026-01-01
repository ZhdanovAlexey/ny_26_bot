#!/usr/bin/env bash
set -euo pipefail

# Generate a readable SQL dump from ./data/app.db into ./data/dump.sql
# Usage: ./scripts/dump_db.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_PATH="${ROOT_DIR}/data/app.db"
DUMP_PATH="${ROOT_DIR}/data/dump.sql"

if [ ! -f "${DB_PATH}" ]; then
  echo "Local DB not found at ${DB_PATH}"
  echo "Pulling it from docker first..."
  "${ROOT_DIR}/scripts/pull_db.sh"
fi

if ! command -v sqlite3 >/dev/null 2>&1; then
  echo "ERROR: sqlite3 is not installed. Install it with: sudo apt-get install -y sqlite3"
  exit 1
fi

sqlite3 "${DB_PATH}" ".dump" > "${DUMP_PATH}"
echo "OK: dumped to ${DUMP_PATH}"


