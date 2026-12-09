# LAM Events - Unit 05 : projet d'intégration (version « enonce »)

Équipe : ______________________   Classe : ________   Date : ________

Tout ce que demande l'énoncé : 4 conteneurs (db, events-api, weather, gateway), les 6 checkpoints CP0 à CP5 complétés,
`check.py` (40 vérifications), les 5 réponses ci-dessous, la capture de `pytest`. Le kit de départ est complété **sans
changer sa structure** ; les TODO sont remplacés par du code commenté `DONE`.

## Démarrer (une seule commande)

    pwd | grep -q "DATOP2/EXERCISES" && cd Unit05/enonce/lamevents && bash scripts/start.sh

`scripts/start.sh` fait, dans l'ordre, et **arrête tout (`docker compose down`) si une étape échoue** :

1. contrôle Docker et Docker Compose v2 installés et démarrés ;
2. `scripts/gen_env.sh` : crée `.env` depuis `.env.example`, chaque `PASSWORD_xxx` est remplacé par un mot de passe aléatoire (jamais affiché) ;
3. `scripts/check_ports.sh` : les 3 ports de `.env` (passerelle 8000, events-api 8080, weather 8081) sont valides, différents et **libres** ;
4. `docker compose config -q` : le fichier Compose est valide ;
5. `docker compose up -d --build --wait` : attend les **healthchecks** (db, puis events-api + weather, puis gateway).

Ensuite : `bash scripts/check.sh` (check.py avec les ports de ton `.env`) · `bash scripts/test.sh` (pytest dans les conteneurs) · `bash scripts/stop.sh`.

> Si Open-Meteo est bloqué (réseau de l'école) : `WEATHER_OFFLINE=1` dans `.env`, puis `docker compose up -d`.
> Si Unit03/Unit04 tournent encore (ports 8000/8080) : `docker compose down` là-bas, ou change les ports dans `.env`.

URLs : events-api http://localhost:8080/docs · weather http://localhost:8081/docs · passerelle http://localhost:8000

## Ce qui a été complété (checkpoint par checkpoint)

| CP | Fichier | Ce qui a été écrit |
|----|---------|--------------------|
| CP0 | `docker-compose.yml`, `.env.example` | healthchecks, ports et mot de passe pris dans `.env`, `DATABASE_URL` construite par Compose (aucun mot de passe en clair) |
| CP1 | `weather-service/app/main.py` | `requests.get(..., timeout=3)` + `raise_for_status()` ; 503 si Open-Meteo échoue ; 404 si la date n'est pas dans `daily["time"]` ; réponse `date, temp_max_c, rain_mm, outdoor_ok` (≥ 5 °C et pluie < 2 mm) |
| CP2 | `schemas.py`, `routers/events.py` | `title` 3-100, `capacity` 1-500 ; POST 201, PUT 404 + `model_dump(exclude_unset=True)`, DELETE 204 |
| CP3 | `rules.py`, `routers/registrations.py`, `tests/test_rules.py` | règle dans l'ordre « Event is over » → « Student already registered » → « Event is full » (`registered >= capacity`) ; 409 ou 201 ; 3 tests ajoutés (dont le cas limite 29/30 accepté) |
| CP4 | `weather_client.py`, `routers/events.py` | `httpx.get(..., timeout=2.0)`, `None` sur `httpx.HTTPError` ; `detail.weather = get_forecast(event.date)` seulement si `event.outdoor` |
| CP5 | `gateway/nginx.conf`, `docker-compose.yml` | `limit_req_zone ... rate=5r/s` ; `upstream weather_service` ; `limit_req ... burst=10 nodelay` + `limit_req_status 429` ; `if ($reject)` → 401 ; `location /weather` ; service `gateway` décommenté |

## Résultats

Dernière ligne de `python check.py` :  **Result: 40/40 checks passed**

> Honnêteté : cette ligne a été obtenue **hors Docker** (events-api et weather lancés avec uvicorn + SQLite, passerelle NGINX
> **émulée en Python**) car Docker et NGINX ne sont pas disponibles dans l'environnement de travail de l'assistant.
> Les CP0 à CP4 sont donc validés avec le vrai code ; le CP5 (syntaxe `nginx.conf`) et PostgreSQL doivent être confirmés chez toi avec
> `bash scripts/start.sh && bash scripts/check.sh`, puis remplace la ligne ci-dessus par ta propre sortie.
> Détails : `docs/check_py_40_sur_40_sans_docker.txt`.

Capture de `docker compose exec events-api pytest -q` : `docs/pytest_resultats.txt` → **9 passed** (events-api : 4 tests API + 5 tests de la règle),
**4 passed** (weather). À refaire avec `bash scripts/test.sh` pour la vraie capture dans le conteneur.

## Questions (réponses courtes)

1. **Microservice ou monolithe ?** `weather` est un **microservice** : son propre conteneur, son propre déploiement, une seule tâche (la météo),
   aucune base partagée ; on peut l'arrêter ou le remplacer sans toucher au reste. `events-api` est un **monolithe modulaire** : un seul processus
   et une seule base PostgreSQL, mais deux modules séparés (routeur `events` et routeur `registrations`).
2. **4 codes et qui les renvoie.**
   **401** : la **passerelle**, écriture (POST/PUT/DELETE) sans clé API valide. **409** : **events-api**, inscription refusée (événement complet, étudiant déjà inscrit, événement terminé).
   **503** : le service **weather**, Open-Meteo injoignable. **429** : la **passerelle**, plus de 5 requêtes/s (+ burst 10). (Aussi : 404 events-api/weather/passerelle, 422 events-api/weather, 502 passerelle si un service est arrêté.)
3. **Météo arrêtée (`docker compose stop weather`)** : `GET /events/{id}` d'un événement extérieur répond quand même **200** avec `"weather": null`
   (`get_forecast()` attrape l'erreur, timeout 2 s). C'est mieux qu'un 500 : l'événement, la donnée principale, reste lisible ; la météo n'est qu'un
   plus. Une panne d'un service secondaire ne doit pas faire tomber le service principal (dégradation gracieuse). Mesuré : `docs/cp4_weather_arrete.txt`.
4. **Pourquoi la clé dans la passerelle ?** Elle est vérifiée **une seule fois, à l'entrée**, pour tous les services : pas de code de sécurité
   à recopier dans chaque service, une seule configuration à changer, et les services derrière ne voient jamais les requêtes refusées. Le gateway
   écrase aussi `X-User` pour que le client ne puisse pas se faire passer pour un autre. Limite : `events-api` publie le port 8080 pour le
   développement, ce qui contourne la passerelle ; en production on ne publierait que le port de la passerelle.
5. **Unité la plus utile** : **Unit 03** (Docker Compose, `.env`, healthchecks, SQLAlchemy + PostgreSQL, règle métier testée en fonction pure) pour CP0, CP2, CP3 et CP4 ; Unit 04 pour CP5.

## Secrets et rendu

- `.env` est ignoré par git (`.gitignore`) et **exclu du zip** ; `.env.example` ne contient que `PASSWORD_xxx`.
- Les clés de la passerelle `teacher-key-2026` / `student-key-2026` sont les clés **de démonstration publiques** du kit (utilisées par `check.py`) :
  à remplacer par des clés secrètes hors cours.
- Zip à rendre : `lamevents.zip` (sans `.env`, sans `__pycache__`), généré par `bash scripts/make_zip.sh`.
- Bonus de l'énoncé (non faits ici, facultatifs) : `GET /events?search=`, `DELETE .../registrations/{rid}`, mode production, `places_left`.
- `nginx` : si le service `weather` est arrêté **avant** de démarrer la passerelle, NGINX refuse de démarrer (hôte amont introuvable) ; s'il est arrêté **pendant** que la passerelle tourne, on obtient un 502.
