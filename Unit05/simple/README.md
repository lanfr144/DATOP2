# Unit 05 - LAM Events - version SIMPLE

Les 4 idées du projet d'intégration dans **un seul fichier** (`lamevents_simple.py`, environ 130 lignes commentées), sans base de données
(listes en mémoire) et sans les 4 conteneurs. Pour le projet complet de l'énoncé : `../enonce/lamevents`.

```
client --> [passerelle : clé API 401, débit 429] --> [API : validation 422, règle métier 409] --> [météo, si panne : weather = null]
```

| Idée | Code dans `lamevents_simple.py` | Unit |
|---|---|---|
| Passerelle : écrire demande `X-API-Key` (401), 5 req/s + burst 10 (429) | `gateway()` + `RateLimiter` | 04 |
| Validation : `title` 3-100, `capacity` 1-500 → 422 | `EventIn` | 02 |
| Règle métier **pure** : over → déjà inscrit → full → 409 | `registration_problem()` | 03 |
| Dégradation gracieuse : météo en panne → 200 + `weather: null` | `get_forecast()` | 01 + 03 |

```bash
bash scripts/explain.sh     # 9 appels expliqués à l'écran (Docker, conteneur jetable)
bash scripts/test.sh        # 13 tests (la règle : 6 cas, dont 29/30 accepté)
bash scripts/start.sh       # API sur http://localhost:<API_PORT>/docs  (Docker ? -> .env ? -> port libre ? -> healthcheck)
bash scripts/stop.sh
```

Aucun secret : `.env` ne contient que `API_PORT=8085` (ignoré par git ; `.env.example` fourni). `demo-key` est une clé de démonstration publique.
Limites volontaires : pas de PostgreSQL, pas de vrai second service ni de vrai NGINX, pas de PUT : voir `../enonce/lamevents`.
