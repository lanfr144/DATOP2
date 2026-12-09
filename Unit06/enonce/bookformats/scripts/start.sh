#!/usr/bin/env bash
# Démarre tout, étape par étape. Si UNE étape échoue : on arrête TOUT (docker compose down).
cd "$(dirname "$0")/.." || exit 1
echo "== 1/4  Prérequis : Docker doit être installé et démarré =="
command -v docker >/dev/null 2>&1 || { echo "[start] ERREUR : docker introuvable."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[start] ERREUR : le démon Docker ne répond pas."; exit 1; }
echo "== 2/4  Configuration : .env (aucun secret dans ce projet : seulement le port) =="
[ -f .env ] || { cp .env.example .env && echo "[start] .env créé à partir de .env.example"; }
echo "== 3/4  Port : API_PORT doit être libre =="
bash scripts/check_ports.sh || exit 1
echo "== 4/4  Démarrage : build + attente du healthcheck =="
docker compose up -d --build --wait || { echo "[start] ÉCHEC : arrêt de tous les conteneurs"; docker compose down; exit 1; }
docker compose ps
port="$(grep -E '^API_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
echo; echo "[start] OK. Swagger : http://localhost:${port}/docs"
echo "[start] Tests : bash scripts/test.sh   |   Démo : bash scripts/demo_curl.sh   |   Arrêt : bash scripts/stop.sh"
