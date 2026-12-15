# CLAUDE.md

> Lu à chaque session. Court (< 100 lignes) : chaque ligne doit changer le comportement de Claude.
> Réponds toujours en français à l'utilisateur.

## Projet
- **Nom** : DATOP2 (Data & Operations 2, semestre 3), exercices de l'utilisateur `lanfr144`.
- **Objectif** : réaliser, vérifier et documenter les exercices de chaque unité (`UnitXX`, XX = numéro).
- **Stack** : Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, Django, PostgreSQL, Docker Compose, pytest ; Streamlit (Unit04).
- **Dépôt** : `EXERCISES` est la racine git (`origin` = https://github.com/lanfr144/DATOP2, branche `main`).
- **Hors git** : `COURS\UnitXX` (théorie), `LINK`, `_rangement` (journal des déplacements, md5), `lost+found.txt`.
- **Structure clé** : `UnitXX/todo_unitXX.txt` (ce qu'il faut réaliser), `UnitXX/simple/` (version minimale pour comprendre),
  `UnitXX/enonce/` (exactement ce que demande l'énoncé, livrables inclus), `Assessment_N/`, `_to_delete/`.

## Commandes essentielles
- L'utilisateur travaille sous **WSL** : le disque `C:` est monté dans `/mnt/c/`
  (`/mnt/c/Users/lanfr144/OneDrive - 365education/Documents/semestre_3/DATOP2/EXERCISES`).
- Démarrer (Docker obligatoire, rien d'autre à installer) : `bash scripts/start.sh` (jamais `./`, le bit exécutable peut manquer).
- Tests : `bash scripts/test.sh` (dans le conteneur) ; en local : `pytest -q` depuis le dossier du projet.
- Démo expliquée : `bash scripts/explain.sh` (simple) ou `bash scripts/demo_curl.sh` (enonce).
- Arrêt : `bash scripts/stop.sh`. Secrets : `bash scripts/gen_env.sh` crée `.env` (aléatoire, jamais affiché).
- Vérifier le dépôt sans le modifier : `git --no-optional-locks status --short`.

Lance toujours les tests avant de déclarer un exercice terminé, et dis ce qui n'a pas pu être testé (ex. Docker absent).

## Conventions
- Code et commentaires : anglais pour le code ; README, explications et démos en **français**.
- Fins de ligne **LF** uniquement (`.gitattributes`) : pas de retour chariot dans les scripts.
- Commits : `UnitXX: message court` (historique existant). Pas d'accent dans les messages de commit.
- Chaque projet fournit `.env.example` (mots de passe = `PASSWORD_<NOM>`) ; `.env` est ignoré par git.
- Ports lus dans `.env` (`API_PORT`), contrôle des ports avant démarrage, healthchecks Compose (`up --wait`).
- Si le démarrage échoue : arrêter tout (`docker compose down`).
- Modifications minimales : ne touche qu'aux fichiers nécessaires à la tâche.

## Règles critiques (ne jamais enfreindre)
- **Commit/push seulement si l'utilisateur le demande explicitement** ; sinon donne les commandes git dans l'ordre.
  Toute série de commandes que tu donnes doit **d'abord se déplacer dans le bon répertoire** (`cd` vers `EXERCISES`, ou vers le
  sous-dossier du projet concerné), puis **vérifier malgré tout qu'on est dans le bon projet** avant d'exécuter quoi que ce soit.
  Format obligatoire (une commande par ligne, chacune annoncée par un `echo`) :
  ```
  cd "/mnt/c/Users/lanfr144/OneDrive - 365education/Documents/semestre_3/DATOP2/EXERCISES" && pwd | grep -q "DATOP2/EXERCISES" && {
  echo 'commande 1' && commande 1 &&
  echo 'commande 2' && commande 2 &&
  echo "ok" || echo "erreur ret=$?"
  } || echo "pas dans DATOP2/EXERCISES"
  ```
  Pour un projet précis, remplace le `cd` par `.../EXERCISES/UnitXX/...` (la garde `DATOP2/EXERCISES` reste valable). Dis aussi, en une phrase,
  où l'on se trouve après la commande.
- Jamais de mot de passe, jeton ou clé en clair (code, README, logs, zip, image Docker) ; signale-les sans les afficher.
- Fichiers : déplacements uniquement, **jamais renommer ni écraser**. Ne supprime rien : déplace vers `EXERCISES\_to_delete`
  (même arborescence) sauf demande explicite de l'utilisateur.
- Ne touche pas à `.git`, aux dépôts git imbriqués ni aux dossiers de sauvegarde (`_backup`).
- Les solutions du prof (`*sol*`, `solution/`, « solution code ») ne s'ouvrent **pas** et ne sont pas copiées dans le dépôt.
- `*.zip`, `*.pdf`, `*.pptx`, `*.wbk` sont ignorés par git (supports du prof et rendus recréables).
- Avant de commiter : le `git status` ne doit montrer aucun `.env`. Demander avant toute action irréversible
  (force push, `reset --hard`, suppression définitive).
- En cas de doute sur le périmètre, poser une question plutôt que deviner.

## Mémoire et compaction

### Où mettre l'information
| Type d'information | Où |
|---|---|
| Règles permanentes | Ce fichier |
| État en cours, décisions, TODO | `NOTES.md` (réécrit, jamais accumulé) |
| Détails longs (journaux, md5, inventaires) | `_rangement/` ou `docs/` du projet, référencés par chemin |
| Sorties d'outils volumineuses | Résumer en 1 à 3 lignes |

### Compact Instructions
Lors d'un `/compact` ou d'une compaction automatique, **conserver** :
1. L'objectif actuel et les critères de réussite
2. Les décisions de l'utilisateur et leur raison (une ligne chacune)
3. Les chemins exacts des fichiers modifiés ou à modifier
4. Les erreurs non résolues et les pistes écartées
5. Les commandes de test et de vérification qui fonctionnent
6. Les prochaines étapes, dans l'ordre

**Supprimer** : sorties brutes et logs traités, contenu complet des fichiers lus, tentatives abandonnées, politesses.

### Hygiène de session
- Une tâche = une session ; compacter vers 60 % du contexte.
- Avant une compaction ou une pause, mettre à jour `NOTES.md` (Objectif, Fait, Reste à faire, Pièges).
- À la reprise, lire `NOTES.md` en premier.

## Façon de travailler
1. Explorer avant de modifier (lire, ne pas supposer) ; inventaire puis questions groupées si c'est ambigu.
2. Une étape à la fois : vérifier la précédente (tests, md5 avant/après, `git status`) avant la suivante.
3. Pour chaque exercice choisi : `simple/` puis `enonce/`, chacun avec README, démo, `.env.example`, scripts.
4. Tester sur une copie (hors dossier utilisateur) pour ne pas laisser de `__pycache__`, `.pytest_cache`, `venv`.
5. Résumer en 2 à 3 lignes : ce qui a changé, ce qui n'a pas pu être vérifié, la décision attendue.

## Style de réponse
- Concis, en français, sans récapitulatif de ce qui vient d'être fait ; signaler hypothèses et incertitudes.
- Citer les fichiers avec `chemin:ligne`.
