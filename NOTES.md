# NOTES.md (état de la session, réécrit à chaque pause)

## Objectif
Réaliser les exercices UnitXX choisis (versions `simple` et `enonce`), sans commit ni push par Claude.

## Fait
- Rangement COURS/EXERCISES, doublons vers `_to_delete`, `lost+found.txt`, `.gitattributes` (LF).
- Unit01-04 : réalisées et testées par l'utilisateur.
- Unit07 (Authentification et sécurité) : `enonce` (29 tests) et `simple` (7 tests) ; commit local `529f7ae`.

## Reste à faire (ordre de priorité)
1. **Push bloqué** : `origin/main` (`933c1c9`) et la branche locale ont deux historiques sans ancêtre commun
   (même message « DATOP2 exercises: Units 01-04 »). Choisir : fusion `--allow-unrelated-histories` ou push forcé.
2. Unit07 « Python Package (v2) » : théorie Q1-6, parties A à C, branche `unit07-package`.
3. Unités non faites : 04bis, 05, 06, 08 (l'utilisateur dit laquelle faire).
4. Questions ouvertes : diapositives restées dans `COURS`, propositions de `lost+found.txt`, jeton Elasticsearch en clair
   dans `docker_recuperation.docx` (à révoquer).

## Pièges connus
- Docker absent dans l'environnement de Claude : compose, healthchecks et `start.sh` jusqu'au bout non testés.
- WSL : `C:` = `/mnt/c/` ; lancer les scripts avec `bash scripts/xxx.sh`.
- `.env` ne doit jamais être ajouté (vérifier `git status --short` avant `git commit`).
