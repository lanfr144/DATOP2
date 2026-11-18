#!/usr/bin/env bash
# Book&Ride - restore a backup made by scripts/backup.sh (default: the most recent one).
# Usage (from bookandride/): bash scripts/restore.sh [backups/<date>]
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a

DIR="${1:-$(ls -d backups/*/ 2>/dev/null | sort | tail -1)}"
DIR="${DIR%/}"
[ -f "$DIR/books.sql" ] || { echo "No backup found. Usage: bash scripts/restore.sh backups/<date>"; exit 1; }
read -r -p "Restore $DIR ? The current books, rentals and photos will be REPLACED [y/N] " answer
[ "$answer" = "y" ] || { echo "Cancelled."; exit 0; }

docker compose exec -T db psql -q -v ON_ERROR_STOP=1 -U "$DB_USER" -d "$DB_NAME" < "$DIR/books.sql"
docker compose exec -T rentals-db psql -q -v ON_ERROR_STOP=1 -U "$RENTALS_DB_USER" -d "$RENTALS_DB_NAME" < "$DIR/rentals.sql"
docker compose exec -T api tar xzf - -C /data/photos < "$DIR/photos.tgz"
echo "Restored from $DIR"
