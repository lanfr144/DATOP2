# Unit 07 - Structure d'un paquet Python - version ENONCE

Tout ce que demande l'énoncé « Unit 07 - Python Package (v2) » : partie A (obligatoire), partie B (obligatoire),
partie C (bonus), réponses théoriques et livrables.

| Élément de l'énoncé | Où |
|---|---|
| Partie A - premier paquet | `myproject/` ; démo : `bash scripts/part_docker.sh a` ; sortie : `bookandride/docs/part_a_output.txt` |
| Partie B - paquet Book&Ride | `bookandride/api/` (`pyproject.toml`, `src/bookandride_api/`, `tests/`, `Dockerfile`) + `docker-compose.yml` |
| Partie C - wheel (bonus) | démo : `bash scripts/part_docker.sh c` ; sortie : `bookandride/docs/part_c_wheel_output.txt` |
| Exercices théoriques 1-6 | `answers.md` |
| Captures `pytest` et `pip show bookandride-api` | `bookandride/docs/pytest_29_passed.txt`, `bookandride/docs/pip_show_bookandride-api.txt` |
| Branche `unit07-package` | commandes git en fin de ce fichier (aucun commit ni push fait par Claude) |

## Partie B : ce qui a changé par rapport à l'API de l'Unit 07 (authentification)

| Avant (`../../enonce/bookandride/api`) | Après (`bookandride/api`) |
|---|---|
| `app/` | `src/bookandride_api/` (+ `__init__.py` avec `__version__`) |
| imports `from app...` dans les tests | `from bookandride_api...` ; imports internes déjà **relatifs** (`from .db`, `from ..models`) |
| `requirements.txt` | `[project] dependencies` dans `pyproject.toml` ; `pytest`, `httpx`, `build` dans `[dev]` |
| `uvicorn app.main:app` | `uvicorn bookandride_api.main:app` |
| Dockerfile : `pip install -r requirements.txt` + `COPY . .` | `COPY pyproject.toml README.md` + `COPY src` + `pip install .` |
| code monté en volume, `--reload` | aucun volume : le paquet est dans l'image, on reconstruit (`up --build`) |
| `calculate_price` dans `app/pricing.py` | déjà dans `pricing.py` (étape 5 de l'énoncé : rien à déplacer) |
| 29 tests | **29 tests** (dont `test_pricing.py` : 40 min = 10.0 EUR) |

Écart assumé : l'énoncé dit de copier **toutes** les lignes de `requirements.txt` dans `dependencies`. Les deux outils de
test (`pytest`, `httpx`) vont dans `[dev]` (réponse 4 de `answers.md`) ; tout le reste est dans `dependencies`.

## Démarrer l'API installée comme paquet (Docker uniquement)

```bash
cd bookandride
bash scripts/start.sh        # Docker ? -> .env ? -> port libre ? -> build + healthchecks (db puis api)
bash scripts/demo_curl.sh    # démo expliquée (inscription, login, 401/403/404)
bash scripts/test.sh         # 29 passed, dans un conteneur construit depuis le paquet
bash scripts/stop.sh         # arrêt (stop.sh -v efface aussi la base)
```

* Swagger : `http://localhost:<API_PORT>/docs` (8080 par défaut, comme dans l'énoncé). Le port vient de `.env` ;
  si l'API de l'Unit 07 (authentification) tourne déjà, `check_ports.sh` le signale : arrête-la d'abord.
* `.env` est créé par `scripts/gen_env.sh` (secrets aléatoires, jamais affichés), ignoré par git ; `.env.example` ne contient que `PASSWORD_xxx`.
* Si le démarrage échoue, `start.sh` exécute `docker compose down` : tout est arrêté.

## Développer sans Docker

```bash
cd bookandride/api
python -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q                     # 29 passed
```

## Ce qui n'a pas pu être vérifié ici

Docker n'est pas disponible dans l'environnement de Claude : `docker compose up`, les healthchecks, `start.sh`
jusqu'au bout et `docker build` n'ont pas été exécutés. Ont été exécutés pour de vrai (Python 3.10) : l'installation
éditable, les 29 tests, la construction du wheel, son installation seule dans un environnement neuf, le démarrage de l'API
depuis ce wheel (`/health` répond 200), le YAML du compose (lu et analysé), la syntaxe et les cas d'échec des scripts.
L'étape 8 de la partie B (Swagger sur le port 8080 via Docker) reste donc à faire chez toi.

## Commandes git (branche `unit07-package`, un commit par partie)

Voir la réponse de Claude : ces commandes sont à lancer toi-même, depuis `EXERCISES`.
