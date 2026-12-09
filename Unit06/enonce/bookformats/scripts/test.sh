#!/usr/bin/env bash
# Lance les 20 tests dans le conteneur (attendu : 20 passed).
cd "$(dirname "$0")/.." || exit 1
docker compose exec api python -m pytest -q -p no:cacheprovider "$@"
