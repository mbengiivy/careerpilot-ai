#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${PROJECT_ROOT}/backups"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

BACKUP_FILE="${BACKUP_DIR}/careerpilot_$(date +%Y%m%d_%H%M%S).dump"
TEMP_FILE="${BACKUP_FILE}.tmp"

cleanup() {
    rm -f "$TEMP_FILE"
}
trap cleanup EXIT

cd "$PROJECT_ROOT"

echo "Checking PostgreSQL availability..."
docker compose exec -T postgres pg_isready

echo "Creating database backup..."

docker compose exec -T postgres sh -c '
    PGPASSWORD="$POSTGRES_PASSWORD" pg_dump \
        -h 127.0.0.1 \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB" \
        -Fc
' > "$TEMP_FILE"

if [[ ! -s "$TEMP_FILE" ]]; then
    echo "ERROR: Backup file is empty."
    exit 1
fi

echo "Validating backup archive..."

docker compose exec -T postgres pg_restore --list \
    < "$TEMP_FILE" > /dev/null

mv "$TEMP_FILE" "$BACKUP_FILE"
chmod 600 "$BACKUP_FILE"

echo
echo "Backup completed successfully."
echo "File: $BACKUP_FILE"
du -h "$BACKUP_FILE"
