#!/usr/bin/env bash
set -euo pipefail

# Copy SQLite DB from the docker-compose bot container/volume into ./data/app.db
# Usage: ./scripts/pull_db.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${ROOT_DIR}/data"
OUT_DB="${OUT_DIR}/app.db"

mkdir -p "${OUT_DIR}"

cd "${ROOT_DIR}"

echo "Pulling DB to: ${OUT_DB}"

if docker compose ps -q bot >/dev/null 2>&1 && [ -n "$(docker compose ps -q bot)" ]; then
  # Container is running — simplest and avoids guessing the volume name.
  docker compose exec -T bot sh -c 'cat /data/app.db' > "${OUT_DB}"
  echo "OK: copied from running container."
  exit 0
fi

# Fallback: copy from the named docker volume (compose default naming: <project>_<volume>)
PROJECT_NAME="$(basename "${ROOT_DIR}")"
VOLUME_NAME="${PROJECT_NAME}_bot_data"

if ! docker volume inspect "${VOLUME_NAME}" >/dev/null 2>&1; then
  echo "ERROR: bot container is not running and docker volume '${VOLUME_NAME}' not found."
  echo "Hint: run 'docker compose up -d' in ${ROOT_DIR} or pass the correct volume name by editing this script."
  exit 1
fi

docker run --rm \
  -v "${VOLUME_NAME}:/data:ro" \
  -v "${OUT_DIR}:/out" \
  alpine sh -c 'cp -f /data/app.db /out/app.db'

echo "OK: copied from docker volume '${VOLUME_NAME}'."


