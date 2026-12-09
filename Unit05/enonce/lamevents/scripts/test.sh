#!/usr/bin/env bash
# Les tests pytest dans les conteneurs (c'est la "capture" demandée). Attendu : 9 passed (events-api) puis 4 passed (weather).
cd "$(dirname "$0")/.." || exit 1
echo "== events-api : 4 tests API + 5 tests de la règle métier =="
docker compose exec events-api pytest -q -p no:cacheprovider "$@" || exit 1
echo "== weather : 4 tests =="
docker compose exec weather pytest -q -p no:cacheprovider "$@"
