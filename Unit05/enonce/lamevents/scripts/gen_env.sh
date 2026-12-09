#!/usr/bin/env bash
# Crée .env à partir de .env.example en remplaçant chaque PASSWORD_xxx par un vrai mot de passe aléatoire.
# Ne touche PAS à un .env existant (pour ne pas casser la base déjà créée avec l'ancien mot de passe).
cd "$(dirname "$0")/.." || exit 1
if [ -f .env ]; then echo "[env] .env existe déjà : conservé tel quel."; exit 0; fi
[ -f .env.example ] || { echo "[env] ERREUR : .env.example introuvable."; exit 1; }
pw="$(python3 -c 'import secrets; print(secrets.token_hex(16))' 2>/dev/null || openssl rand -hex 16)"
[ -n "$pw" ] || { echo "[env] ERREUR : impossible de générer un mot de passe (python3 ou openssl requis)."; exit 1; }
sed "s/PASSWORD_xxx/${pw}/g" .env.example > .env
chmod 600 .env 2>/dev/null
echo "[env] .env créé avec un mot de passe aléatoire (jamais affiché, jamais dans git)."
