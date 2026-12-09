# Book&Ride unifié

Un seul projet qui réunit ce qui avait été fait séparément : le **paquet Python** de l'Unit 07 (JWT, Argon2id, rôles) comme base,
le **prix plafonné par jour** de l'Unit 03, et la **passerelle NGINX**, les **photos**, l'**import/export**, la **vue de la base** et les **métriques** de l'Unit 04.
Les raisons des choix sont dans [`docs/adr/ADR-004-unification.md`](docs/adr/ADR-004-unification.md). Base de départ de l'Unit 08.

```
client --:GATEWAY_PORT--> gateway (NGINX) --/auth /books /rentals /admin--> api (paquet bookandride_api) --> db (PostgreSQL)
                               |--/photos/--> volume "photos" (lecture seule)        (le jeton JWT est vérifié par l'API)
```

## Démarrer

```bash
pwd | grep -q "DATOP2/EXERCISES" && cd bookandride-unified && bash scripts/start.sh
```

`scripts/start.sh` : (1) Docker et Compose v2 présents, (2) `.env` généré avec des secrets aléatoires (`gen_env.sh`, jamais affichés), (3) port de la passerelle libre
(`check_ports.sh`), (4) `docker compose config -q`, (5) `up -d --build --wait` (healthchecks db → api → gateway) ; **au moindre échec : `docker compose down`**.

| Commande | Rôle |
|---|---|
| `bash scripts/demo_curl.sh` | démo guidée à travers la passerelle (401/403, identité par jeton, routes fermées, 429) |
| `bash scripts/test.sh` | **41 tests** dans un conteneur jetable construit depuis le paquet |
| `bash scripts/backup.sh` / `restore.sh` | base PostgreSQL + photos dans `backups/<date>/` (ignoré par git) |
| `bash scripts/stop.sh` (`-v` efface les données) | arrêt |

Swagger : `http://localhost:<GATEWAY_PORT>/docs` (bouton *Authorize* : colle l'`access_token` **sans** `Bearer`).
Rôle admin : inscris-toi avec l'e-mail de `ADMIN_EMAILS` (dans `.env`).

## Qui peut faire quoi

| Route | Anonyme | Utilisateur | Admin |
|---|---|---|---|
| `POST /auth/register`, `/auth/login` ; `GET /auth/me` | oui, oui ; 401 | oui | oui |
| `GET /books`, `/books/{id}`, `/books/export?format=json\|xml` | oui | oui | oui |
| `POST/PUT/DELETE /books…`, `PUT/DELETE /books/{id}/photo`, `POST /books/import` | 401 | 403 | oui |
| `GET /rentals/bikes…` ; `PUT/DELETE /rentals/bikes/{id}/photo` | lecture ; 401 | lecture ; 403 | oui |
| `POST /rentals/start`, `/rentals/stop`, `GET /rentals/me`, `/rentals/export`, `/rentals/{id}` | 401 | **les siennes** (404 sinon) | tout voir et arrêter |
| `GET /rentals` | 401 | les siennes | toutes |
| `GET /admin/database` (hashes masqués) | 401 | 403 | oui |
| `GET /photos/…` | oui (fichier servi par NGINX) | oui | oui |
| `GET /metrics` | **404 à la passerelle** (interne, pour Prometheus) | | |

## D'où vient chaque morceau

| Morceau | Source |
|---|---|
| Paquet `bookandride_api` (src layout, `pyproject.toml`, image `pip install .`) ; auth, rôles, BOLA/IDOR, 29 tests | Unit 07 `python-package/enonce` |
| Prix : 0,25 €/min, plafond **12 € par jour de 24 h** | Unit 03 (stretch goal) à la place du plafond global |
| Passerelle NGINX : débit 429, erreurs JSON, photos `/photos/`, `client_max_body_size`, routes inconnues 404 | Unit 04 `gateway/templates` (sans les clés d'API) |
| Photos de livres et de vélos, import/export JSON+XML (`defusedxml`), export de mes locations, vue de la base, `Location` à la création | Unit 04 `api` et `rentals-service` |
| Métriques Prometheus (`/metrics`, label = modèle de route) | Unit 04 `rentals-service` |
| `/rentals/me`, admin sur les écritures, masquage des hashes, tests `test_unified.py` | nouveau |
| Sauvegarde/restauration, scripts de démarrage avec contrôle des ports | Unit 04 et Unit 07, adaptés |

## Secrets

`.env` est ignoré par git (`.gitignore`) et ne va jamais dans un zip ; `.env.example` ne contient que des `PASSWORD_xxx` (`DB_PASSWORD`, `JWT_SECRET`).
La base n'est pas publiée ; l'API non plus (seule la passerelle l'est).

## Honnêteté sur ce qui a été vérifié

- **41 tests passent** (`docs/pytest_41_passed.txt`), sur SQLite, hors Docker.
- `demo_curl.sh` a été exécutée avec une **passerelle émulée en Python** (`docs/demo_curl_sans_docker.txt`) : ni Docker, ni NGINX, ni PostgreSQL n'étaient disponibles. Le modèle `default.conf.template`
  dérive de celui de l'Unit 04 (que tu as fait tourner) mais sa version unifiée n'a **pas** été lue par un vrai NGINX : à confirmer chez toi avec `bash scripts/start.sh && bash scripts/demo_curl.sh`
  (le photo-serveur `/photos/` et le débit 429 en particulier).
- Pas encore repris : l'interface Streamlit de l'Unit 04 (elle utilise des clés d'API ; à porter vers un login JWT) et le conteneur Prometheus (Unit 08).
