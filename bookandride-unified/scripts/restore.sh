#!/usr/bin/env bash
# Restaure une sauvegarde faite par scripts/backup.sh (par défaut : la plus récente).
# Usage : bash scripts/restore.sh [backups/<date>]
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
DIR="${1:-$(ls -d backups/*/ 2>/dev/null | sort | tail -1)}"
DIR="${DIR%/}"
[ -f "$DIR/bookandride.sql" ] || { echo "Aucune sauvegarde trouvée. Usage : bash scripts/restore.sh backups/<date>"; exit 1; }
read -r -p "Restaurer $DIR ? Les livres, locations, comptes et photos actuels seront REMPLACÉS [y/N] " answer
[ "$answer" = "y" ] || { echo "Annulé."; exit 0; }
docker compose exec -T db psql -q -v ON_ERROR_STOP=1 -U "$DB_USER" -d "$DB_NAME" < "$DIR/bookandride.sql"
docker compose exec -T api tar xzf - -C /data/photos < "$DIR/photos.tgz"
echo "Restauré depuis $DIR"
