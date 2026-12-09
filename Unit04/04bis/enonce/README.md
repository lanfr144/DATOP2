# Unit 04bis - Status codes & methods - version ENONCE

| Énoncé (fiche « HTTP Status Codes & Methods ») | Où |
|---|---|
| Exercice 1 : 10 situations -> code | `answers.md`, prouvé par `../simple/codes_demo.py` |
| Exercice 2 : corriger 5 erreurs de la fiche | `answers.md` |
| Exercice 3 A : `curl -i` | `scripts/ex3_curl.sh` |
| Exercice 3 B : `requests`, `r.history`, `allow_redirects=False` | `scripts/ex3_requests.py` |
| Exercice 3, plan B sans internet : l'API Book&Ride | `scripts/ex3_bookandride.py` |
| Sortie réelle des scripts | `docs/ex3_output.txt` |

## Lancer l'exercice 3 sans internet (Docker uniquement)

```bash
bash status_lab/scripts/start.sh                    # Docker ? -> .env ? -> port libre ? -> build + healthcheck
bash scripts/ex3_curl.sh                            # http://localhost:8090 par défaut (LAB_PORT du .env)
pip install requests && python scripts/ex3_requests.py
bash status_lab/scripts/stop.sh
```

Avec internet : `bash scripts/ex3_curl.sh https://httpbin.org` et `python scripts/ex3_requests.py https://httpbin.org`.

`status_lab` n'a aucun secret ; son `.env` ne contient que le port. Si le démarrage échoue, `start.sh` exécute `docker compose down`.

## Ce qui n'a pas pu être vérifié ici

Docker n'est pas disponible dans l'environnement de travail : `docker compose up`, le healthcheck et le build de
`status_lab` ne sont pas testés. L'application `status_lab/app.py` et les trois scripts ont été exécutés pour de vrai
(Python 3.10, `uvicorn` local) ; les sorties sont dans `docs/ex3_output.txt`. Les vrais `httpbin.org` et
JSONPlaceholder n'ont pas été appelés (réseau fermé) ; l'étape « base arrêtée -> 503 » demande ton Docker.
