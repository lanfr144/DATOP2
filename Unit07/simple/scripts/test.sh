#!/usr/bin/env bash
# Lance les tests dans le conteneur (attendu : 7 passed).
cd "$(dirname "$0")/.." || exit 1
docker compose exec api pytest -q "$@"
