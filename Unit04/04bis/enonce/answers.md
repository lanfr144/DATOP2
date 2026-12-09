# Unit 04bis - Status codes & methods : réponses aux exercices

Chaque réponse a été **vérifiée par exécution** : exercice 1 par `../simple/codes_demo.py` (11 tests),
exercice 3 par `docs/ex3_output.txt` (sortie réelle des scripts).

## Exercice 1 - quel code ?

| n° | Situation | Code | Pourquoi |
|---|---|---|---|
| 1 | `GET /books/7`, le livre existe | **200 OK** | lecture réussie, le résultat est dans le corps |
| 2 | `POST /books`, données valides | **201 Created** | une ressource existe maintenant ; l'en-tête `Location` donne son URL |
| 3 | `POST /books` avec `"year": "abc"` | **422 Unprocessable Content** | le JSON est lisible mais la valeur viole le contrat (FastAPI/Pydantic) |
| 4 | `POST /rentals/start` sans `X-API-Key` | **401 Unauthorized** | « qui es-tu ? » : pas d'identité |
| 5 | `POST /rentals/start`, vélo déjà loué | **409 Conflict** | requête valide mais en conflit avec l'état des données |
| 6 | Clé valide, un élève fait `DELETE /books/7` | **403 Forbidden** | identifié, mais pas autorisé |
| 7 | `DELETE /health` | **405 Method Not Allowed** | la route existe, pas avec cette méthode (en-tête `Allow: GET`) |
| 8 | Conteneur rentals arrêté, appel via la passerelle | **502 Bad Gateway** | la passerelle n'obtient aucune réponse de l'amont |
| 9 | 40 requêtes en 1 s via la passerelle | **429 Too Many Requests** | limite de débit dépassée (`Retry-After`) |
| 10 | Le service books met 90 s via NGINX | **504 Gateway Timeout** | l'amont répond trop lentement |

Paires piégeuses : 401/403 (identité / droit), 400/422 (illisible / valeurs fausses), 502/504 (amont absent / amont lent),
404/405 (route inconnue / mauvaise méthode).

## Exercice 2 - la fiche fausse, corrigée

| Ligne fausse | Correction | Explication |
|---|---|---|
| `200 No Content / Success with no body` | **204 No Content** (et `200 OK` = succès, résultat dans le corps) | « sans contenu » est le rôle du 204, p. ex. après un `DELETE` |
| `301 Moved Permanently / Accepted request` | **301 : redirection permanente, nouvelle URL** | « Accepted » est le sens du 202 |
| `302 Found / Resource created (POST)` | **302 : redirection temporaire** | « créé » est le sens du 201 ; avec 302 un POST peut devenir GET (307 garde la méthode) |
| `304 Not Modified / Processing in progress` | **304 : ta copie en cache est toujours valable (pas de corps)** | « en cours » n'est pas un 304 (202 si traitement différé) |
| `502 Service Unavailable / Server overloaded` | **502 Bad Gateway** (le 503 est « Service Unavailable ») | 502 = la passerelle reçoit une réponse absente ou cassée de l'amont |

Les cinq autres lignes (201, 401, 403, 404, 405) sont justes.

## Exercice 3 - provoquer les codes soi-même

Environnement : `httpbin.org` et JSONPlaceholder ne sont pas joignables depuis l'environnement où j'ai travaillé ; les
scripts tournent donc sur `status_lab`, un serveur local qui les imite (Docker, port lu dans `.env`) ; ils acceptent aussi
`https://httpbin.org` en argument. La sortie réelle est dans `docs/ex3_output.txt`.

### A - dans le terminal (`scripts/ex3_curl.sh`)

| Commande | Prévision | Obtenu | Ligne de statut / 2 en-têtes |
|---|---|---|---|
| `curl -i .../status/418` | 418 | **418** | `HTTP/1.1 418 I'm a Teapot` ; `content-type: text/plain`, `content-length: 37` |
| `curl -i -X DELETE .../get` | 405 | **405** | `HTTP/1.1 405 Method Not Allowed` ; `allow: GET`, `content-type: application/json` |
| `curl -i .../posts/999999` | 404 | **404** | `HTTP/1.1 404 Not Found` ; `content-length: 2` (corps `{}`) |

**Quelle réponse a un en-tête `Allow` ?** Celle du 405 : elle dit quelles méthodes la route accepte.

### B - en Python (`scripts/ex3_requests.py`)

La boucle affiche `301 -> 200 OK` parce que **`requests` suit les redirections automatiquement** : la 301 a un en-tête
`Location`, le client y va et affiche le code de la **dernière** réponse (200).

- `r.history` contient les réponses intermédiaires : ici `[<Response [301]>]` (et `r.history[0].headers["Location"]` = `/get`).
- Avec `allow_redirects=False`, `requests` s'arrête à la première réponse : `r.status_code == 301`, `r.history == []`,
  et on lit `Location` soi-même. C'est la bonne façon de **déboguer** une redirection.
- Les autres lignes : 200/201/204 -> `ok`, 404/418/429/500/503 -> `ERROR` (`r.ok` vaut `False` dès 400).
- Bon réflexe : tester le code (`r.ok`, `raise_for_status()`) **avant** `r.json()`, car un corps d'erreur n'a pas la forme des données attendues.

### Sans internet : l'API Book&Ride (`scripts/ex3_bookandride.py`)

`GET /books/999999` -> 404 · `DELETE /health` -> 405 (+ `Allow`) · `POST /books` invalide -> 422 · base arrêtée
(`docker compose stop db`) puis `GET /health` -> 503. Le script vérifie les trois premiers cas contre l'API de l'Unit 07
(`http://localhost:8080`) et indique la dernière étape à faire à la main.

## Méthode de débogage en 3 secondes (fiche, diapo 10)

1. Aucune réponse ? C'est une erreur **réseau** (hôte, port, conteneur arrêté), pas un code de statut
   (`ConnectionError`, voir la dernière ligne de `docs/ex3_output.txt`).
2. Le premier chiffre : 2 ok, 3 regarde ailleurs, 4 corrige la requête, 5 regarde le serveur.
3. Lire le corps et les en-têtes (`detail`, `Location`, `Allow`, `Retry-After`), puis corriger.
