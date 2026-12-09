#!/usr/bin/env bash
# Démarre tout, étape par étape. Si UNE étape échoue : on arrête TOUT (docker compose down).
cd "$(dirname "$0")/.." || exit 1
stop_all() { echo "[start] ÉCHEC : $1"; echo "[start] Arrêt de tous les conteneurs du projet..."; docker compose down; exit 1; }

echo "== 1/5  Prérequis : Docker + Docker Compose v2 installés et démarrés =="
command -v docker >/dev/null 2>&1 || { echo "[start] ERREUR : docker introuvable (installe Docker Desktop)."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[start] ERREUR : le démon Docker ne répond pas (démarre Docker Desktop)."; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "[start] ERREUR : 'docker compose' (v2) introuvable."; exit 1; }

echo "== 2/5  Configuration : .env doit exister et ne plus contenir de PASSWORD_xxx =="
bash scripts/gen_env.sh || exit 1
if grep -q 'PASSWORD_' .env; then echo "[start] ERREUR : .env contient encore des PASSWORD_xxx (supprime .env puis relance)."; exit 1; fi

echo "== 3/5  Port : celui de la passerelle doit être libre =="
bash scripts/check_ports.sh || exit 1

echo "== 4/5  Le fichier Compose est-il valide ? =="
docker compose config -q || { echo "[start] ERREUR : docker-compose.yml ou .env invalide."; exit 1; }

echo "== 5/5  Démarrage : build + attente des healthchecks (db -> api -> gateway) =="
docker compose up -d --build --wait || stop_all "un conteneur n'est pas devenu 'healthy' (voir : docker compose logs)"
docker compose ps
port="$(grep -E '^GATEWAY_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
admin="$(grep -E '^ADMIN_EMAILS=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
echo
echo "[start] OK."
echo "        Swagger  : http://localhost:${port}/docs   (bouton Authorize : colle l'access_token SANS 'Bearer')"
echo "        Admin    : inscris-toi avec l'e-mail de ADMIN_EMAILS (${admin}) pour obtenir le rôle admin"
echo "        Démo     : bash scripts/demo_curl.sh   |   Tests : bash scripts/test.sh   |   Arrêt : bash scripts/stop.sh"
