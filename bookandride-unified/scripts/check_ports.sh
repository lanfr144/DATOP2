#!/usr/bin/env bash
# Contrôle du port AVANT de démarrer : GATEWAY_PORT (lu dans .env) doit être un nombre valide ET libre.
# Code retour 0 = tout va bien, 1 = problème. (Seul port publié : l'API et la base restent internes.)
cd "$(dirname "$0")/.." || exit 1
[ -f .env ] || { echo "[ports] ERREUR : .env absent (lance scripts/gen_env.sh)."; exit 1; }
port="$(grep -E '^GATEWAY_PORT=' .env | tail -1 | cut -d= -f2- | tr -d '[:space:]\r')"
if ! [[ "$port" =~ ^[0-9]+$ ]] || [ "$port" -lt 1024 ] || [ "$port" -gt 65535 ]; then
  echo "[ports] ERREUR : GATEWAY_PORT='$port' invalide (attendu : un nombre entre 1024 et 65535 dans .env)."; exit 1
fi
# Si une connexion TCP réussit, quelqu'un écoute déjà sur ce port.
if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
  echo "[ports] ERREUR : le port $port est déjà utilisé (Unit03/04/05 tourne encore ? 'docker compose ps' dans l'autre dossier)."
  echo "[ports]         Libère-le ou change GATEWAY_PORT dans .env."; exit 1
fi
echo "[ports] OK : le port $port est libre."
