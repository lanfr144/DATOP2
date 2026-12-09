#!/usr/bin/env bash
# Sauvegarde la base PostgreSQL ET les photos dans ./backups/<date>/ (hors de Docker : survit à "down -v",
# à "docker volume prune", à une réinitialisation de Docker Desktop ou à un nouveau PC). Le service db et api doivent tourner.
# Attention : books.sql contient les hashes Argon2 des utilisateurs : le dossier backups/ est ignoré par git.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
DIR="backups/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DIR"
docker compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" --clean --if-exists > "$DIR/bookandride.sql"
docker compose exec -T api tar czf - -C /data/photos . > "$DIR/photos.tgz"
echo "Sauvegarde écrite dans $DIR"
ls -lh "$DIR"
