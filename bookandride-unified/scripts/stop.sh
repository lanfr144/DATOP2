#!/usr/bin/env bash
# Arrête les conteneurs. Avec "-v" on efface aussi la base ET les photos (comptes, livres et locations disparaissent).
cd "$(dirname "$0")/.." || exit 1
if [ "${1:-}" = "-v" ]; then
  echo "[stop] Arrêt + suppression des données (volumes dbdata et photos) : fais d'abord scripts/backup.sh si tu y tiens"
  docker compose down -v
else
  echo "[stop] Arrêt (les données sont conservées ; ajoute -v pour les effacer)"; docker compose down
fi
