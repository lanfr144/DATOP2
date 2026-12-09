# Unit 06 - sérialisation - version SIMPLE

Un livre en JSON, XML et YAML, dans **un seul fichier** (`app.py`, environ 80 lignes commentées).

```
octets reçus --(Content-Type)--> dict --(Pydantic)--> livre valide --(Accept)--> octets envoyés
```

| Ce qu'on apprend | Où dans `app.py` |
|---|---|
| `Content-Type` choisit le parseur (415 si inconnu, 400 si cassé) | `kind`, `read` |
| `Accept` choisit le format de la réponse (406 si impossible) | `wanted`, `write` |
| JSON/YAML = validation **stricte**, XML = **lax** (que du texte) | `create`, ligne `strict=(k != "xml")` |
| Sécurité : `yaml.safe_load`, pas de pickle, XML sans DTD | `read` |

```bash
bash scripts/explain.sh     # démo expliquée à l'écran (Docker, conteneur jetable)
bash scripts/test.sh        # 7 tests
bash scripts/start.sh       # API sur http://localhost:<API_PORT>/docs (Docker ? -> .env ? -> port libre ? -> healthcheck)
bash scripts/stop.sh
```

Aucun secret ; le `.env` ne contient que le port (8084 ; la version complète `../enonce/bookformats` utilise 8083).
Limites volontaires : pas de q-values dans `Accept`, pas de `/convert`, pas d'ISBN, pas de schéma JSON : voir `../enonce/bookformats`.
