#!/usr/bin/env bash
# Lance les tests dans un conteneur jetable construit depuis le PAQUET (attendu : 41 passed).
cd "$(dirname "$0")/.." || exit 1
docker compose --profile test run --rm --build tests pytest -q "$@"
