#!/usr/bin/env bash
# Arrête les conteneurs. Avec "-v" on efface aussi la base (les comptes créés disparaissent).
cd "$(dirname "$0")/.." || exit 1
if [ "${1:-}" = "-v" ]; then echo "[stop] Arrêt + suppression des volumes (aucun ici : la base est en mémoire)"; docker compose down -v
else echo "[stop] Arrêt (la base est en mémoire : les comptes disparaissent de toute façon)"; docker compose down; fi
