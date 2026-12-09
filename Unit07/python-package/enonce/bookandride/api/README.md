# bookandride-api

API Book&Ride (FastAPI) : mots de passe Argon2id, jetons JWT, rôles et propriété des locations.
Distribution `bookandride-api`, paquet importable `bookandride_api`.

```bash
python -m pip install -e ".[dev]"      # développement
pytest -q                               # 29 tests
JWT_SECRET=<32+ caractères aléatoires> uvicorn bookandride_api.main:app
```
