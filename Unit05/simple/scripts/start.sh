#!/usr/bin/env bash
# Démarre étape par étape ; au moindre échec : docker compose down.
cd "$(dirname "$0")/.." || exit 1
echo "== 1/4  Docker présent et démarré ? =="
command -v docker >/dev/null 2>&1 || { echo "[start] ERREUR : docker introuvable."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[start] ERREUR : le démon Docker ne répond pas."; exit 1; }
echo "== 2/4  .env (aucun secret : seulement le port) =="
[ -f .env ] || { cp .env.example .env && echo "[start] .env créé"; }
echo "== 3/4  Port libre ? =="
bash scripts/check_ports.sh || exit 1
echo "== 4/4  Build + healthcheck =="
docker compose up -d --build --wait || { echo "[start] ÉCHEC : arrêt de tout"; docker compose down; exit 1; }
port="$(grep -E '^API_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
echo "[start] OK : http://localhost:${port}/docs  (écrire = en-tête X-API-Key: demo-key)"
echo "[start] démo : bash scripts/explain.sh  |  tests : bash scripts/test.sh  |  arrêt : bash scripts/stop.sh"
