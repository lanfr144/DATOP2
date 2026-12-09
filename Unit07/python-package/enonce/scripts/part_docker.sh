#!/usr/bin/env bash
# Lance la partie A ou C dans un conteneur Python jetable (rien à installer sauf Docker).
#   bash scripts/part_docker.sh a    # partie A : myproject (paquet minimal)
#   bash scripts/part_docker.sh c    # partie C : wheel de bookandride-api
# Le dossier du projet est monté en LECTURE SEULE ; tout se passe dans une copie dans le conteneur.
cd "$(dirname "$0")/.." || exit 1
case "${1:-}" in a|A) s=part_a_inside.sh; arg=/src/myproject;; c|C) s=part_c_inside.sh; arg=/src/bookandride/api;;
  *) echo "usage : bash scripts/part_docker.sh a|c"; exit 1;; esac
command -v docker >/dev/null 2>&1 || { echo "[run] ERREUR : docker introuvable."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[run] ERREUR : le démon Docker ne répond pas (Docker Desktop démarré ? intégration WSL activée ?)."; exit 1; }
echo "[run] Pas de port publié ici (le conteneur est jetable) : aucun contrôle de port nécessaire."
docker run --rm -v "$PWD":/src:ro python:3.12-slim bash "/src/scripts/$s" "$arg" \
  && echo "[run] OK" || { echo "[run] ECHEC (code $?)"; exit 1; }
