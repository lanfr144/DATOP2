#!/usr/bin/env bash
# Arrête les 4 conteneurs. Option --volumes : supprime aussi la base (données perdues).
cd "$(dirname "$0")/.." || exit 1
docker compose down "$@"
