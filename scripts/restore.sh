#!/usr/bin/env sh
set -eu
if [ -f .env ]; then set -a; . ./.env; set +a; fi
FILE="${1:?Usage: scripts/restore.sh backups/file.sql.gz}"
: "${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in .env}"
if [ ! -f "$FILE" ]; then echo "Backup file not found: $FILE" >&2; exit 1; fi
echo "WARNING: this replaces the current AEGIS database."
printf "Type RESTORE to continue: "
read CONFIRM
[ "$CONFIRM" = "RESTORE" ] || { echo "Cancelled."; exit 1; }
gunzip -c "$FILE" | docker compose exec -T db sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" psql -v ON_ERROR_STOP=1 -U aegis -d aegis'
echo "Restore finished. Verify application health and tenant records before reopening traffic."
