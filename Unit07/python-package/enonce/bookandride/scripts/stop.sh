#!/usr/bin/env bash
# Arrête les conteneurs. Avec "-v" on efface aussi la base (les comptes créés disparaissent).
cd "$(dirname "$0")/.." || exit 1
if [ "${1:-}" = "-v" ]; then echo "[stop] Arrêt + suppression des données (volume dbdata)"; docker compose down -v
else echo "[stop] Arrêt (les données sont conservées ; ajoute -v pour les effacer)"; docker compose down; fi
