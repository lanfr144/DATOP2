#!/usr/bin/env bash
# Le port LAB_PORT (lu dans .env) doit être un nombre valide ET libre. 0 = ok, 1 = problème.
cd "$(dirname "$0")/.." || exit 1
[ -f .env ] || { echo "[ports] ERREUR : .env absent (cp .env.example .env)."; exit 1; }
port="$(grep -E '^LAB_PORT=' .env | tail -1 | cut -d= -f2- | tr -d '[:space:]\r')"
if ! [[ "$port" =~ ^[0-9]+$ ]] || [ "$port" -lt 1024 ] || [ "$port" -gt 65535 ]; then
  echo "[ports] ERREUR : LAB_PORT='$port' invalide (1024-65535)."; exit 1; fi
if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
  echo "[ports] ERREUR : le port $port est déjà utilisé. Libère-le ou change LAB_PORT dans .env."; exit 1; fi
echo "[ports] OK : le port $port est libre."
