#!/usr/bin/env bash
# Lance les 29 tests dans le conteneur de l'API (attendu : 29 passed).
cd "$(dirname "$0")/.." || exit 1
docker compose exec api pytest -q "$@"
