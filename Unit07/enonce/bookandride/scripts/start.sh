#!/usr/bin/env bash
# Démarre tout, étape par étape. Si UNE étape échoue : on arrête TOUT (docker compose down).
cd "$(dirname "$0")/.." || exit 1
stop_all() { echo "[start] ÉCHEC : $1"; echo "[start] Arrêt de tous les conteneurs du projet..."; docker compose down; exit 1; }

echo "== 1/4  Prérequis : Docker doit être installé et démarré (Docker Desktop) =="
command -v docker >/dev/null 2>&1 || { echo "[start] ERREUR : docker introuvable."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[start] ERREUR : le démon Docker ne répond pas."; exit 1; }

echo "== 2/4  Configuration : .env doit exister et ne plus contenir de PASSWORD_xxx =="
bash scripts/gen_env.sh || exit 1
if grep -q 'PASSWORD_' .env; then echo "[start] ERREUR : .env contient encore des PASSWORD_xxx (remplace-les ou relance gen_env.sh)."; exit 1; fi

echo "== 3/4  Ports : le port de l'API doit être libre =="
bash scripts/check_ports.sh || exit 1

echo "== 4/4  Démarrage : build + attente des healthchecks (db puis api) =="
docker compose up -d --build --wait || stop_all "un conteneur n'est pas devenu 'healthy' (voir : docker compose logs)"
docker compose ps
port="$(grep -E '^API_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
echo
echo "[start] OK. Swagger : http://localhost:${port}/docs  (bouton Authorize : colle l'access_token SANS 'Bearer')"
echo "[start] Tests    : bash scripts/test.sh     |  Démo guidée : bash scripts/demo_curl.sh"
