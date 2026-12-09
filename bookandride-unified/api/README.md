# bookandride-api

API Book&Ride unifiée (FastAPI) : mots de passe Argon2id, jetons JWT, rôles, propriété des locations, livres avec photos,
import/export JSON/XML, vélos, métriques Prometheus, prix plafonné par jour. Distribution `bookandride-api`, paquet importable `bookandride_api`.

```bash
python -m pip install -e ".[dev]"      # développement
pytest -q                               # 41 tests (SQLite, aucun secret à fournir)
JWT_SECRET=<32+ caractères aléatoires> uvicorn bookandride_api.main:app
```

Voir le README du projet (`../README.md`) pour la passerelle, Docker et la table des droits.
