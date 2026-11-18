# Book&Ride – Unit 04 : API gateway & microservices

```
client ──:GATEWAY_PORT (8000)──► gateway (NGINX)
                                   ├─ /books…    ──► api (books)         ──► db (PostgreSQL)
                                   └─ /rentals…  ──► rentals (+ X-User-Id) ──► rentals-db (PostgreSQL)
                                       ▲ X-API-Key vérifiée, 10 req/s par IP
prometheus (optionnel) ──scrape /metrics──► rentals
```

```
bookandride/
├── docker-compose.yml          ← 5 conteneurs (+ prometheus avec --profile monitoring)
├── .env / .env.example         ← ports, mots de passe, clés API, limites (.env jamais commité)
├── gateway/templates/default.conf.template   ← config NGINX (variables remplies depuis .env)
├── gateway/nginx.conf.reference              ← version du sujet avec valeurs fixes (non utilisée)
├── prometheus/prometheus.yml.template
├── api/                        ← service books (ex-monolithe) : app/, tests/
├── rentals-service/            ← microservice rentals : app/, tests/ (+ /metrics)
├── frontend/                   ← interface web Streamlit (client du gateway)
├── docs/adr/ADR-001-architecture.md, ADR-002-api-gateway.md, ADR-003-photos.md
└── scripts/checkpoint1.sh … checkpoint4.sh
```

## Démarrage (5 étapes)
```bash
cp .env.example .env                      # 1. remplacer les valeurs PASSWORD_*
docker compose up -d --build --wait       # 2. 5 conteneurs "healthy"
curl http://localhost:8000/health         # 3. {"status":"ok","component":"gateway"}
docker compose exec rentals pytest -q     # 4. 12 passed
docker compose exec api pytest -q         # 5. 2 passed
```
Ou les scripts : `bash scripts/checkpoint1.sh` … `checkpoint4.sh`.

> Unit03 et Unit04 utilisent le même nom de projet Compose (`bookandride`) et donc le même volume
> `dbdata` : c'est voulu (les livres créés en Unit03 sont retrouvés), mais ne lancez pas les deux en même temps.

## Démonstration (curl)
```bash
curl  -w '\n\nhttp_code=%{http_code}\n' -s http://localhost:8000/books/health                                   # books service
curl  -w '\n\nhttp_code=%{http_code}\n' -s http://localhost:8000/rentals/health                                 # rentals service
curl  -w '\n\nhttp_code=%{http_code}\n' -s -X POST http://localhost:8000/books -H "Content-Type: application/json" \
     -d '{"title":"Dune","author":"Frank Herbert","stock":5}'                # public : 201
curl  -w '\n\nhttp_code=%{http_code}\n' -s "http://localhost:8000/books?search=dune"
curl  -w '\n\nhttp_code=%{http_code}\n' -i -X POST http://localhost:8000/rentals/start -H "Content-Type: application/json" \
     -d '{"bike_id":"BIKE-02"}'                                              # sans clé : 401
curl  -w '\n\nhttp_code=%{http_code}\n' -s -X POST http://localhost:8000/rentals/start -H "X-API-Key: <API_KEY_USER1>" \
     -H "Content-Type: application/json" -d '{"bike_id":"BIKE-07"}'          # 201, user_id 1
curl  -w '\n\nhttp_code=%{http_code}\n' -s -X POST http://localhost:8000/rentals/stop -H "X-API-Key: <API_KEY_USER1>" \
     -H "Content-Type: application/json" -d '{"rental_id":1}'                # 0.25 €
curl  -w '\n\nhttp_code=%{http_code}\n' -s http://localhost:8000/rentals -H "X-API-Key: <API_KEY_USER1>"        # mes locations
for i in $(seq 1 40); do curl -s -o /dev/null  -w '\n\nhttp_code=%{http_code}\n' http://localhost:8000/books; done | sort | uniq -c   # 429
curl -s http://localhost:8000/unknown                                        # 404 au niveau du gateway
```
Résultats obtenus lors du test (2026-10-28) : 401 sans clé ; un faux `X-User-Id: 1` est écrasé par
le gateway (user_id 2) ; flood = 23 × 200 / 17 × 429 ; `docker compose stop rentals` → books 200, rentals 502.

## Interface web (Streamlit)
**http://localhost:8501** (`FRONTEND_PORT`) — démarrée avec les autres conteneurs (`docker compose up -d --build --wait`).

| Onglet | Ce qu'on peut faire |
|---|---|
| 📚 Livres | rechercher, ajouter (avec couverture ou lien), modifier, changer / retirer la couverture, supprimer |
| 🚲 Vélos | voir les vélos (photo, disponible / loué), ajouter un vélo avec sa photo, louer |
| 🧾 Mes locations | locations en cours (durée et prix estimé), terminer une location, historique et total dépensé |
| 🗄️ Base de données | les 2 bases en lecture seule : tables, colonnes (type, clé primaire), nombre de lignes, contenu paginé et filtrable, aperçu des photos |

Barre latérale : choix du compte (utilisateur 1 / 2 = clés du `.env`, autre clé, ou visiteur sans clé)
et état des services (gateway, livres, locations).

L'interface est un **client du gateway** (`GATEWAY_URL=http://gateway:80`), comme `curl` : elle ne parle
jamais directement aux services ni aux bases, donc les clés API, le rate limiting et le routage s'appliquent.
Toutes ses requêtes viennent de la même IP (le conteneur `frontend`) : elles partagent la limite de 10 req/s.
Les clés `API_KEY_USER1/2` sont passées au conteneur pour le confort du lab ; en production,
chaque utilisateur se connecterait avec sa propre clé ou un jeton.

Sans Docker : `cd frontend && pip install -r requirements.txt && GATEWAY_URL=http://localhost:8000 streamlit run app.py`

## Visualiser les bases de données
Menu **🗄️ Base de données** de l'interface, ou directement (clé API obligatoire, lecture seule) :
```bash
curl -s "http://localhost:8000/books/database?limit=20" -H "X-API-Key: $API_KEY_USER1"
curl -s "http://localhost:8000/rentals/database?table=bikes&limit=20&offset=0" -H "X-API-Key: $API_KEY_USER1"
```
Chaque service décrit **sa propre base** (database per service) : l'interface ne se connecte jamais aux
bases. Réponse : moteur, nom de la base, taille, et pour chaque table ses colonnes, son nombre de lignes et
une page de lignes (`limit` 1–500, `offset`). Les noms de tables viennent de la base elle-même (pas d'injection SQL).
La vue des locations montre les locations de **tous** les utilisateurs : en production, elle serait réservée à un administrateur.

## Erreurs dans l'interface
Chaque erreur affiche un résumé en français et un lien **🔎 Voir le détail de l'erreur** (`?error=<id>`) :
code HTTP et sa signification, **qui a répondu** (le gateway, un service, ou un proxy / autre programme si la
réponse n'est pas du JSON), que faire, la requête envoyée (clé API masquée), les en-têtes et le corps de la
réponse, la durée. La page contient aussi le tableau de tous les codes utilisés par Book&Ride.
L'interface appelle le gateway **sans proxy** (`trust_env=False`, `NO_PROXY`) : sur un réseau d'école ou
d'entreprise, un proxy pouvait répondre « 404 Not Found » à la place du gateway.

## Export / import (JSON ou XML)
| Méthode | URL | Rôle |
|---|---|---|
| GET | `/books/export?format=json\|xml&search=&author=&min_stock=` | télécharge les livres qui correspondent aux restrictions (public) |
| POST | `/books/import?mode=merge\|replace&confirm=&search=&author=&min_stock=` (multipart `file`, **clé API**) | importe ; seuls les livres du fichier qui respectent les restrictions sont pris |
| GET | `/rentals/export?format=json\|xml&bike_id=&status=running\|finished&since=&until=` (clé API) | télécharge **mes** locations |

- `merge` : un livre de même titre + auteur est mis à jour, sinon créé. `replace` (+ `confirm=true`) : les
  livres qui correspondent aux restrictions sont d'abord supprimés. Rapport : `created`, `updated`,
  `deleted`, `skipped` (hors restrictions), `errors` (livre invalide, avec son numéro), `warnings`.
- XML lu avec `defusedxml` (protégé contre XXE et « billion laughs ») ; 5 Mo et 5000 livres maximum.
- Les photos sont exportées comme **point d'accès** (`photo_url`) ; les fichiers restent sur le serveur de fichiers.
- Pas d'import des locations : les prix sont calculés par le serveur et ne doivent pas venir d'un fichier.

```bash
curl -s -o books.json "http://localhost:8000/books/export?format=json&search=dune"
curl -s -X POST "http://localhost:8000/books/import?mode=merge" -H "X-API-Key: $API_KEY_USER1" -F "file=@books.json"
```

## Persistance des données et sauvegardes
Les bases et les photos sont dans des **volumes Docker nommés** (`bookandride_dbdata`, `bookandride_rentalsdata`,
`bookandride_photos`, noms fixes). Ils survivent à `docker compose down`, `up --build` et au redémarrage du PC.
Ils sont **effacés** par : `docker compose down -v`, `docker volume rm/prune`, `docker system prune --volumes`,
« Clean / Purge data » ou « Reset to factory defaults » de Docker Desktop.
Vérifier : `docker volume ls | grep bookandride` (même nom avant et après un déploiement = mêmes données).

```bash
bash scripts/backup.sh                      # -> backups/<date>/books.sql, rentals.sql, photos.tgz
bash scripts/restore.sh                     # restaure la sauvegarde la plus récente (demande confirmation)
```
Le dossier `backups/` est hors de Docker (il survit à tout) et ignoré par git (données personnelles).

## Photos des livres et des vélos (ADR-003)
L'**image** est stockée sur un **serveur de fichiers** (volume Docker `photos`, servi en lecture seule par le
gateway sur `/photos/`) ; la **base** ne garde que son **point d'accès** (`photo_url`). Justification : `docs/adr/ADR-003-photos.md`.

| Méthode | URL | Résultat |
|---|---|---|
| PUT | `/books/{id}/photo` (multipart, champ `photo`, **clé API**) | 200 + `photo_url` ; 415 si ce n'est pas un JPEG/PNG/WebP ; 413 si > 5 Mo |
| DELETE | `/books/{id}/photo` (clé API) | 204 |
| POST / PUT | `/books` avec `"photo_url": "https://…"` | lien externe accepté (422 si ce n'est pas http/https) |
| PUT / DELETE | `/rentals/bikes/{BIKE-xx}/photo` (clé API) | 200 + `photo_url` / 204 |
| GET | `/rentals/bikes`, `/rentals/bikes/{BIKE-xx}` (clé API) | vélos, photo et `rented` |
| GET | `/photos/books/…`, `/photos/bikes/…` | l'image, servie directement par NGINX (cache 7 jours) |

```bash
curl -s -X PUT http://localhost:8000/books/1/photo -H "X-API-Key: $API_KEY_USER1" -F "photo=@dune.jpg;type=image/jpeg"
curl -s -o cover.jpg http://localhost:8000/photos/books/book-1-....jpg      # URL renvoyée ci-dessus
```

## Variables (.env)
| Variable | Défaut | Rôle |
|---|---|---|
| `GATEWAY_PORT` | 8000 | seul port publié sur la machine |
| `GATEWAY_LISTEN_PORT` | 80 | port d'écoute de NGINX dans le conteneur |
| `RATE_LIMIT` / `RATE_BURST` | 10r/s / 20 | limitation de débit par IP |
| `API_KEY_USER1` / `API_KEY_USER2` | (secrets) | clés API → user 1 / user 2 |
| `API_PORT`, `RENTALS_PORT` | 8080 | ports internes des services |
| `DB_*`, `RENTALS_DB_*` | | identifiants et ports des 2 PostgreSQL |
| `PROMETHEUS_PORT` | 9090 | Prometheus (127.0.0.1 seulement) |
| `MAX_PHOTO_MB` | 5 | taille max d'une photo (gateway + services) |
| `FRONTEND_PORT` | 8501 | interface web Streamlit |

## Réponses – Check your understanding
1. **Responsabilités prises par le gateway :** authentification (clé API → user id), rate limiting,
   routage par chemin ; aussi masquer les ports internes, rejeter les routes inconnues, journaliser.
2. **Pourquoi rentals ne doit pas publier 8080 :** sinon un client contourne le gateway et envoie
   le `X-User-Id` de son choix ; la sécurité repose sur le gateway comme point d'entrée unique.
3. **Gateway = point de défaillance unique :** plusieurs réplicas derrière un load balancer,
   health checks + redémarrage automatique (`restart: always`, Kubernetes), configuration simple.
4. **Titre du livre avec chaque location :** appel HTTP de rentals vers l'API books (synchrone :
   latence + dépendance) ou copie des données nécessaires via des événements (asynchrone, cohérence
   à terme). Plus de jointure SQL possible.
5. **Le découpage valait-il la peine ?** « Ça dépend » : pour une petite boutique, probablement non
   (complexité > bénéfices) ; oui si rentals doit évoluer/scaler indépendamment ou être confié à une autre équipe.

## Corrections apportées (2026-10-28)
- `docker-compose.yml` (indentation perdue, YAML invalide) réécrit selon la référence du sujet.
- `prometheus.yml` contenait une copie de `test_rentals_api.py` : remplacé par une vraie config.
- `models.py` : `IndentationError` (1re ligne indentée) corrigée.
- Fichiers à plat répartis entre `api/` (books) et `rentals-service/` ; `rentals` retiré du service books.
- `test_api.py` du service books ne testait que books : ajout d'un test « /rentals n'existe plus ici ».
- Ports, mots de passe, clés API et limites de débit : plus aucune valeur en dur, tout vient de `.env`
  (NGINX via template `envsubst`, Prometheus via `sed` au démarrage).
- Healthchecks sur les 6 conteneurs (voir tableau) : le gateway ne démarre que lorsque les services répondent.

## Healthchecks
| Conteneur | Où | Test |
|---|---|---|
| gateway | `docker-compose.yml` | `wget http://127.0.0.1:${GATEWAY_LISTEN_PORT}/health` |
| api | `api/Dockerfile` (`HEALTHCHECK`) | GET `/health` (teste aussi PostgreSQL) |
| rentals | `rentals-service/Dockerfile` (`HEALTHCHECK`) | GET `/rentals/health` (teste aussi sa BD) |
| db, rentals-db | `docker-compose.yml` | `pg_isready` |
| prometheus | `docker-compose.yml` | `wget http://127.0.0.1:${PROMETHEUS_PORT}/-/healthy` |

`docker compose ps` doit afficher `(healthy)` partout ; `docker compose up --wait` attend cet état.

## Synchronisation avec Unit 03 et le cheat sheet HTTP (Unit 04bis)
- `rentals-service` applique la même règle de prix que l'Unit 03 (plafond de 12 € **par jour**).
- **201 + `Location`** sur `POST /books` et `POST /rentals/start` ; `GET /rentals/{id}` (seulement vos locations, sinon 404).
- Erreurs produites par le gateway en **JSON** : `429` avec **`Retry-After: 1`**, `502` / `504`
  (`{"detail": "Upstream service unavailable"}`) au lieu de la page HTML de NGINX.
