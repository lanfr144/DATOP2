#!/usr/bin/env bash
# Book&Ride - backup of BOTH databases and of the photos into ./backups/<date>/
# The backup lives outside Docker: it survives "docker compose down -v", "docker volume prune",
# a Docker Desktop reset or a new PC.   Usage (from bookandride/): bash scripts/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a

DIR="backups/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DIR"
docker compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" --clean --if-exists > "$DIR/books.sql"
docker compose exec -T rentals-db pg_dump -U "$RENTALS_DB_USER" -d "$RENTALS_DB_NAME" --clean --if-exists > "$DIR/rentals.sql"
docker compose exec -T api tar czf - -C /data/photos . > "$DIR/photos.tgz"
echo "Backup written to $DIR"
ls -lh "$DIR"
