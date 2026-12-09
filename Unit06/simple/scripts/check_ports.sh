#!/usr/bin/env bash
# Contrôle du port AVANT de démarrer : API_PORT (lu dans .env) doit être un nombre valide ET libre. 0 = ok, 1 = problème.
cd "$(dirname "$0")/.." || exit 1
[ -f .env ] || { echo "[ports] ERREUR : .env absent (lance scripts/start.sh ou cp .env.example .env)."; exit 1; }
port="$(grep -E '^API_PORT=' .env | tail -1 | cut -d= -f2- | tr -d '[:space:]\r')"
if ! [[ "$port" =~ ^[0-9]+$ ]] || [ "$port" -lt 1024 ] || [ "$port" -gt 65535 ]; then
  echo "[ports] ERREUR : API_PORT='$port' invalide (attendu : 1024 à 65535 dans .env)."; exit 1; fi
if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
  echo "[ports] ERREUR : le port $port est déjà utilisé (un autre projet tourne ? 'docker compose ps')."
  echo "[ports]         Libère-le ou change API_PORT dans .env."; exit 1; fi
echo "[ports] OK : le port $port est libre."
