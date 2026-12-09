#!/usr/bin/env bash
# Crée lamevents.zip pour le rendu : SANS .env, sans caches, sans bases locales, sans zip précédent.
cd "$(dirname "$0")/.." || exit 1
rm -f lamevents.zip
name="$(basename "$PWD")"
( cd .. && python3 - "$name" <<'PY'
import sys, zipfile, os
name = sys.argv[1]
skip_dirs = {"__pycache__", ".pytest_cache", "venv", ".venv", ".git"}
with zipfile.ZipFile(f"{name}/lamevents.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(name):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for f in files:
            if f in (".env", "lamevents.zip") or f.endswith((".pyc", ".db")) or (f.startswith(".env.") and f != ".env.example"):
                continue
            p = os.path.join(root, f)
            z.write(p, os.path.join("lamevents", os.path.relpath(p, name)))
print("lamevents.zip créé (sans .env)")
PY
)
unzip -l lamevents.zip | grep -E "\.env($|\.)" | grep -v ".env.example" && { echo "ERREUR : un .env est dans le zip"; rm -f lamevents.zip; exit 1; }
exit 0
