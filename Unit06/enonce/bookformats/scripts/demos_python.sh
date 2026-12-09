#!/usr/bin/env bash
# Checkpoints 1 et 5 (démos Python) dans un conteneur jetable : les formats, puis le danger de pickle.
cd "$(dirname "$0")/.." || exit 1
docker compose run --rm --no-deps api sh -c 'echo "=== CP1 : un objet, cinq formats ==="; python demo/serialize_demo.py; echo; echo "=== CP5 : pickle exécute du code ==="; python demo/pickle_danger.py'
