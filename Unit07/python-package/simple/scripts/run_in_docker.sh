#!/usr/bin/env bash
# Lance la démo dans un conteneur Python jetable : rien à installer sur ta machine à part Docker.
# Le dossier du projet est monté en LECTURE SEULE ; tout se passe dans une copie à l'intérieur du conteneur.
cd "$(dirname "$0")/.." || exit 1
command -v docker >/dev/null 2>&1 || { echo "[run] ERREUR : docker introuvable."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[run] ERREUR : le démon Docker ne répond pas (Docker Desktop démarré ? intégration WSL activée ?)."; exit 1; }
echo "[run] Aucun port à contrôler ni de healthcheck ici : la démo n'ouvre aucun service (voir ../enonce/bookandride pour l'API)."
docker run --rm -v "$PWD":/src:ro python:3.12-slim bash /src/scripts/explain_inside.sh /src/myproject \
  && echo "[run] OK" || { echo "[run] ECHEC (code $?)"; exit 1; }
