#!/usr/bin/env bash
# Lance check.py (le vérificateur du prof) avec les ports de TON .env. Usage : bash scripts/check.sh [N]
cd "$(dirname "$0")/.." || exit 1
[ -f .env ] || { echo "[check] .env absent : lance d'abord scripts/start.sh"; exit 1; }
val() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | tr -d '[:space:]\r'; }
export EVENTS_URL="http://localhost:$(val EVENTS_PORT)" WEATHER_URL="http://localhost:$(val WEATHER_PORT)" GATEWAY_URL="http://localhost:$(val GATEWAY_PORT)"
exec python3 check.py "$@"
