#!/usr/bin/env bash
# Démarre les 4 conteneurs, étape par étape. Si UNE étape échoue : on arrête TOUT (docker compose down).
cd "$(dirname "$0")/.." || exit 1
echo "== 1/5  Prérequis : Docker + Docker Compose installés et démarrés =="
command -v docker >/dev/null 2>&1 || { echo "[start] ERREUR : docker introuvable (installe Docker Desktop)."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[start] ERREUR : le démon Docker ne répond pas (démarre Docker Desktop)."; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "[start] ERREUR : 'docker compose' (v2) introuvable."; exit 1; }
echo "== 2/5  Secrets : .env (mot de passe aléatoire, ignoré par git) =="
bash scripts/gen_env.sh || exit 1
grep -q "PASSWORD_xxx" .env && { echo "[start] ERREUR : .env contient encore PASSWORD_xxx : supprime .env puis relance."; exit 1; }
echo "== 3/5  Ports : passerelle, events-api et weather doivent être libres =="
bash scripts/check_ports.sh || exit 1
echo "== 4/5  Configuration Compose valide ? =="
docker compose config -q || { echo "[start] ERREUR : docker-compose.yml / .env invalide."; exit 1; }
echo "== 5/5  Démarrage : build + attente des healthchecks (db -> events-api + weather -> gateway) =="
docker compose up -d --build --wait || {
  echo "[start] ÉCHEC : logs puis arrêt de tous les conteneurs"; docker compose logs --tail=30; docker compose down; exit 1; }
docker compose ps
g="$(grep -E '^GATEWAY_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
e="$(grep -E '^EVENTS_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
w="$(grep -E '^WEATHER_PORT=' .env | cut -d= -f2- | tr -d '[:space:]\r')"
echo; echo "[start] OK."
echo "        events-api : http://localhost:${e}/docs   weather : http://localhost:${w}/docs   gateway : http://localhost:${g}"
echo "        Vérif : bash scripts/check.sh   |   Tests : bash scripts/test.sh   |   Arrêt : bash scripts/stop.sh"
[ "$(grep -E '^WEATHER_OFFLINE=' .env | cut -d= -f2-)" = "0" ] && echo "        (Open-Meteo bloqué ? mets WEATHER_OFFLINE=1 dans .env puis : docker compose up -d)"
