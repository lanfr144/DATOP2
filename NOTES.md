# NOTES.md (état de la session, réécrit à chaque pause)

## Objectif
Réaliser les exercices UnitXX choisis (versions `simple` et `enonce`), sans commit ni push par Claude.

## Fait
- Rangement COURS/EXERCISES, doublons vers `_to_delete`, `lost+found.txt`, `.gitattributes` (LF).
- Unit01-04 : réalisées et testées par l'utilisateur.
- Unit07 (Authentification et sécurité) : `enonce` (29 tests) et `simple` (7 tests) ; commit `529f7ae`.
- Unit07 « Python Package (v2) » : `Unit07/python-package/{simple,enonce}` (parties A-C, réponses `answers.md`, 29 tests) ; à commiter sur la branche `unit07-package`.
- GitHub : `main` poussé (`6323a1d`) ; ancien historique distant gardé dans la branche `backup-remote-nov16`.

## Audit du 2026-12-09 (tests relancés sur copies)
- Faits et testés : Unit01 (4 tests), Unit02 (5 + 13 + 4), Unit03 (14), Unit04 (7 + 15), Unit07 auth (29 + 7), paquet (29 + 1).
- Non fait : Unit08 (Prometheus/Grafana, pas de todo_unit08.txt).
- Captures manquantes : Unit02 02b (pytest) et 02c (/hello/, POST 201, 400, DELETE 204, recherche) ; seule `screenshot_docs.png` existe.
- Intégration Book&Ride : Unit07 (JWT) est bâti sur le monolithe du kit, pas sur la gateway/rentals-service de l'Unit04
  (clé d'API) ; son pricing n'a pas le plafond par jour de l'Unit03 ni `/rentals/me` ; décision attendue : unifier ou non.

## Mise à jour 2026-12-09 (après l'audit)
- Unit04bis : `Unit04/04bis/{simple,enonce}` (11 tests simple ; réponses `answers.md`, scripts ex3, `status_lab` Docker, sorties dans `docs/`).
- Unit05 LamEvents : `Unit05/simple` (13 tests) et `Unit05/enonce/lamevents` (CP0-CP5, events-api 9 tests, weather 4 tests,
  check.py 40/40 **hors Docker, passerelle NGINX émulée en Python** : à confirmer avec `bash scripts/start.sh && bash scripts/check.sh`).
- Unit06 bookformats : `Unit06/enonce/bookformats` (20 tests, démo 24/24 conformes, zip sans .env) et `Unit06/simple` (7 tests + explain.py).
- Mots de passe : `PASSWORD_xxx` dans `.env.example`, `.env` généré par `scripts/gen_env.sh` (Unit05) ; ports lus dans `.env` + `check_ports.sh`.
- À commiter (rien n'est commité) : Unit04/04bis, Unit05, Unit06, CLAUDE.md, NOTES.md, todo_unit0X.txt, .gitattributes, docx d'énoncés.

## Décisions du 2026-12-09
- Book&Ride UNIFIÉ : OUI -> `bookandride-unified/` (paquet Unit07 + prix par jour Unit03 + passerelle/photos/import-export/vue base/métriques Unit04 ;
  identité par JWT, plus de clés d'API ; un seul service API + une base ; ADR-004). 41 tests ; démo curl testée avec passerelle émulée (pas de Docker/NGINX ici).
- Base de l'Unit08 : le paquet (donc `bookandride-unified`) : OUI.  `unit07-package` fusionné dans `main` : OUI (fast-forward).
- `.gitattributes`, `todo_unit0X.txt` ajoutés à git ; `Assessment_1/` et `docker_recuperation.docx` dans `.gitignore` (le docx est hors du dépôt, dans DATOP2/) ;
  `Unit01.docx` et `fastapi-post.docx` supprimés de git.
- Pas encore repris dans l'unifié : interface Streamlit (à porter vers JWT), conteneur Prometheus (Unit08).

## Reste à faire (ordre de priorité)
1. Unit08 sur `bookandride-unified` ; porter l'interface Streamlit ; lancer chez soi `bash bookandride-unified/scripts/start.sh` ; décider de l'unification Book&Ride (Unit03 + Unit07 + paquet).
2. Lancer chez l'utilisateur (Docker) : `start.sh` du paquet, étape 8 de la partie B (Swagger sur 8080).
3. Questions ouvertes : diapositives restées dans `COURS`, propositions de `lost+found.txt`, jeton Elasticsearch en clair
   dans `docker_recuperation.docx` (à révoquer).

## Pièges connus
- Docker absent dans l'environnement de Claude : compose, healthchecks et `start.sh` jusqu'au bout non testés.
- WSL : `C:` = `/mnt/c/` ; lancer les scripts avec `bash scripts/xxx.sh`.
- `.env` ne doit jamais être ajouté (vérifier `git status --short` avant `git commit`).
