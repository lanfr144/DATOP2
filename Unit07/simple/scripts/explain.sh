#!/usr/bin/env bash
# Démo expliquée à l'écran (sans serveur) : mot de passe -> hash -> jeton -> 401 / 403 -> attaque.
cd "$(dirname "$0")/.." || exit 1
docker compose run --rm api python explain.py
