#!/usr/bin/env bash
# Partie C de l'énoncé, DANS un conteneur jetable : construire le wheel de bookandride-api, l'installer seul
# dans un environnement neuf, le tester, puis passer en version 0.2.0 et reconstruire.
# Travaille sur une copie de /src/bookandride/api : le dossier de l'utilisateur n'est jamais modifié.
set -u
say()  { printf '\n\033[1m=== %s ===\033[0m\n' "$*"; }
note() { printf '   -> %s\n' "$*"; }
fail() { printf "\n[part C] ECHEC a l'etape : %s\n" "$*"; exit 1; }

SRC="${1:-/src/bookandride/api}"
W="$(mktemp -d)"; cp -r "$SRC" "$W/api"; cd "$W/api" || fail "copie"
rm -rf .venv dist build src/*.egg-info tests/test.db

say "C1. python -m build : quels fichiers apparaissent dans dist/ ?"
python -m pip install --quiet build || fail "pip install build"
python -m build --quiet 2>&1 | tail -2
ls dist/
note "Deux fichiers : le WHEEL (.whl, ce qu'on déploie) et la SDIST (.tar.gz, les sources)."
note "Contenu du wheel (le paquet + ses métadonnées, sans tests ni Dockerfile) :"
python -m zipfile -l dist/*.whl | awk '{print "     " $1}' | sed '1d'

say "C2. Environnement NEUF, seulement le wheel (dépendances tirées de pyproject.toml)"
python -m venv "$W/clean" && . "$W/clean/bin/activate" || fail "venv"
python -m pip install --quiet dist/*.whl || fail "pip install wheel"
pip show bookandride-api | sed -n '1,3p'

say "C3. calculate_price(100) depuis le wheel installé (attendu : 12.0)"
( cd / && python -c "from bookandride_api.pricing import calculate_price; print(calculate_price(100))" ) || fail "import pricing"
( cd / && python -c "import bookandride_api as b; print('__file__ =', b.__file__); print('version  =', b.__version__)" )
note "Le code est dans site-packages : le serveur n'a besoin ni du dossier source ni de git."

say "C3 bis. L'API démarre depuis le wheel seul (SQLite jetable, secret aléatoire jamais affiché)"
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(40))')" DATABASE_URL="sqlite:///$W/demo.db"
( cd "$W" && uvicorn bookandride_api.main:app --port 18080 >"$W/uvicorn.log" 2>&1 & echo $! > "$W/pid" )
ok=0; for i in $(seq 1 30); do
  if python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:18080/health', timeout=2).status == 200 else 1)" 2>/dev/null; then ok=1; break; fi; sleep 1; done
[ "$ok" = 1 ] && python -c "import urllib.request; print('   GET /health ->', urllib.request.urlopen('http://127.0.0.1:18080/health').read().decode())" || { cat "$W/uvicorn.log"; kill "$(cat "$W/pid")" 2>/dev/null; fail "l'API ne repond pas"; }
kill "$(cat "$W/pid")" 2>/dev/null

say "C4. Version 0.2.0 : on change UNE ligne de pyproject.toml et on reconstruit"
deactivate 2>/dev/null; cd "$W/api"
sed -i 's/^version = "0.1.0"/version = "0.2.0"/' pyproject.toml
. "$W/clean/bin/activate" 2>/dev/null; deactivate 2>/dev/null
python -m build --quiet 2>&1 | tail -1
ls dist/
note "Une version = un artefact : 0.1.0 et 0.2.0 coexistent. Revenir en arrière (rollback) = réinstaller l'ancien wheel."

say "Fin de la partie C."
rm -rf "$W"
