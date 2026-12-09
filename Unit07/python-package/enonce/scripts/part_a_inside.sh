#!/usr/bin/env bash
# Démo expliquée de la partie A et C, exécutée DANS un conteneur jetable (voir run_in_docker.sh).
# Elle travaille sur une COPIE de /src/myproject : le dossier de l'utilisateur n'est jamais modifié.
set -u
say()  { printf '\n\033[1m=== %s ===\033[0m\n' "$*"; }
note() { printf '   -> %s\n' "$*"; }
fail() { printf "\n[explain] ECHEC a l'etape : %s\n" "$*"; exit 1; }

SRC="${1:-/src/myproject}"
W="$(mktemp -d)"; cp -r "$SRC" "$W/myproject"; cd "$W/myproject" || fail "copie du projet"
rm -rf .venv dist build src/*.egg-info

say "1. Trois mots : module, paquet, distribution"
find src tests -type f -name '*.py' | sort
note "module = un fichier .py (core.py) ; paquet = un dossier avec __init__.py (src/myproject/) ; distribution = l'archive qu'on installe (créée à l'étape 6)"

say "2. Sans installation, le paquet est INTROUVABLE (c'est le but du dossier src/)"
python -c "import myproject" 2>&1 | tail -1
note "Python cherche d'abord dans le dossier courant : sans src/, l'import aurait 'marché' tout seul et caché un paquet cassé."

say "3. Environnement virtuel + installation en mode éditable (-e)"
python -m venv .venv && . .venv/bin/activate || fail "venv"
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -e ".[dev]" || fail "pip install -e"
note "-e = lien vers src/ : on modifie le code, la modification est visible sans réinstaller."

say "4. Tests (attendu : 1 passed)"
python -m pytest -q || fail "pytest"

say "5. Preuve que le paquet est installé (on lance Python depuis un AUTRE dossier)"
pip show myproject | sed -n '1,4p'
( cd / && python -c "import myproject; print('__file__ =', myproject.__file__); print('add_numbers(2, 3) =', myproject.add_numbers(2, 3))" )

say "6. Construire la distribution (wheel + sdist)"
python -m build --quiet 2>&1 | tail -2
ls dist/
note "Le .whl est un zip : voici son contenu (aucun test, aucun pyproject, seulement le paquet) :"
python -m zipfile -l dist/*.whl | awk '{print "     " $1}' | sed '1d'

say "7. Installer UNIQUEMENT le wheel dans un environnement neuf"
python -m venv "$W/clean" && deactivate 2>/dev/null; . "$W/clean/bin/activate"
python -m pip install --quiet dist/*.whl || fail "pip install wheel"
( cd / && python -c "import myproject; print('__file__ =', myproject.__file__)" )
note "Le fichier est dans site-packages : plus besoin du dossier source ni de git sur la machine cible."
python -c "
import myproject
assert myproject.add_numbers(100, 20) == 120
print('   -> add_numbers(100, 20) =', myproject.add_numbers(100, 20))"

say "Fin : un nom + une version + un contenu défini = un artefact installable partout avec pip."
rm -rf "$W"
