#!/usr/bin/env sh
set -eu
if [ -f .env ]; then set -a; . ./.env; set +a; fi
: "${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in .env}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="$BACKUP_DIR/aegis-$STAMP.sql.gz"
docker compose exec -T db sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -U aegis -d aegis --no-owner --no-acl' | gzip -9 > "$FILE"
echo "Backup created: $FILE"
