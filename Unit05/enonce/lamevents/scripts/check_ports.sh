#!/usr/bin/env bash
# Contrôle des 3 ports AVANT de démarrer : chacun (lu dans .env) doit être valide, distinct et LIBRE. 0 = ok, 1 = problème.
cd "$(dirname "$0")/.." || exit 1
[ -f .env ] || { echo "[ports] ERREUR : .env absent (lance scripts/gen_env.sh)."; exit 1; }
rc=0; seen=" "
for var in GATEWAY_PORT EVENTS_PORT WEATHER_PORT; do
  port="$(grep -E "^${var}=" .env | tail -1 | cut -d= -f2- | tr -d '[:space:]\r')"
  if ! [[ "$port" =~ ^[0-9]+$ ]] || [ "$port" -lt 1024 ] || [ "$port" -gt 65535 ]; then
    echo "[ports] ERREUR : ${var}='${port}' invalide (attendu : 1024 à 65535 dans .env)."; rc=1; continue; fi
  case "$seen" in *" $port "*) echo "[ports] ERREUR : le port $port est utilisé deux fois dans .env (${var})."; rc=1; continue;; esac
  seen="$seen$port "
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "[ports] ERREUR : ${var}=$port est déjà utilisé (Unit03/Unit04 tourne encore ? 'docker compose ps' dans l'autre dossier)."; rc=1
  else echo "[ports] OK : ${var}=$port libre."; fi
done
[ $rc -eq 0 ] || echo "[ports]  -> Libère le port (docker compose down ailleurs) ou change-le dans .env."
exit $rc
