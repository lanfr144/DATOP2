#!/usr/bin/env bash
# Joue les 10 situations et lance les tests dans un conteneur jetable (rien à installer sauf Docker).
cd "$(dirname "$0")/.." || exit 1
command -v docker >/dev/null 2>&1 || { echo "[run] ERREUR : docker introuvable."; exit 1; }
docker info >/dev/null 2>&1 || { echo "[run] ERREUR : le démon Docker ne répond pas."; exit 1; }
echo "[run] Aucun port publié ni secret : conteneur jetable, dossier monté en lecture seule."
docker run --rm -v "$PWD":/src:ro python:3.12-slim bash -c '
  set -e; cp -r /src /tmp/w && cd /tmp/w && pip install -q -r requirements.txt
  echo "== les 10 situations ==";  python codes_demo.py
  echo; echo "== tests ==";          python -m pytest -q -p no:cacheprovider' \
  && echo "[run] OK" || { echo "[run] ECHEC (code $?)"; exit 1; }
