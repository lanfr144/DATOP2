#!/usr/bin/env bash
# Crée .env à partir de .env.example en remplaçant chaque PASSWORD_xxx par un secret aléatoire.
# Ne remplace JAMAIS un .env existant (tu perdrais tes mots de passe et la base deviendrait illisible).
cd "$(dirname "$0")/.." || exit 1
if [ -f .env ]; then echo "[gen_env] .env existe déjà : rien à faire (supprime-le toi-même pour le régénérer)."; exit 0; fi
[ -f .env.example ] || { echo "[gen_env] ERREUR : .env.example introuvable."; exit 1; }
echo "[gen_env] Génération de .env : chaque PASSWORD_xxx devient une valeur aléatoire (jamais affichée)."
umask 077                                   # .env lisible par toi seul
while IFS= read -r line; do
  while [[ "$line" =~ PASSWORD_[A-Z0-9_]+ ]]; do
    secret="$(head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 40)"
    line="${line/${BASH_REMATCH[0]}/$secret}"
  done
  printf '%s\n' "$line"
done < .env.example > .env
echo "[gen_env] OK : .env créé (ignoré par git). Ne le commite pas, ne le mets pas dans le zip."
