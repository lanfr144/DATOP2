#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
docker compose run --rm --no-deps api python -m pytest -q -p no:cacheprovider "$@"
