# Book&Ride – Unit 07 : authentification et sécurité (version `enonce`)

Version qui fait **exactement ce que demande l'énoncé** (*Unit 07 – Authentication & Security*) :
mots de passe Argon2id, `register` / `login` qui émet un JWT, routes protégées par rôle et par
propriétaire (401 / 403 / 404), attaques testées contre sa propre API, **29 tests verts**.

Point de départ : le kit « bookandride-auth » du cours. Les TODO CP1 à CP5 ont été écrits ici ;
la solution du professeur n'a pas été consultée.

## Démarrer (Docker Desktop doit tourner)

```bash
bash scripts/start.sh        # 1 .env  2 ports  3 build + healthchecks  (tout s'arrête si ça échoue)
bash scripts/test.sh         # les 29 tests dans le conteneur  -> 29 passed
bash scripts/demo_curl.sh    # démo guidée à l'écran : 401, 403, usurpation X-User-Id, jeton falsifié
bash scripts/stop.sh         # arrêt (ajouter -v pour effacer la base)
```

Swagger : `http://localhost:<API_PORT>/docs` (par défaut 8080) → bouton **Authorize** → coller
l'`access_token` **sans** le mot `Bearer`.

| Script | Rôle |
|---|---|
| `scripts/gen_env.sh` | crée `.env` depuis `.env.example` : chaque `PASSWORD_xxx` devient un secret aléatoire (jamais affiché, jamais écrasé) |
| `scripts/check_ports.sh` | vérifie que `API_PORT` (lu dans `.env`) est un nombre valide **et libre** |
| `scripts/start.sh` | enchaîne les contrôles, lance `docker compose up -d --build --wait`, et **fait `docker compose down` si une étape échoue** |
| `scripts/test.sh`, `stop.sh`, `demo_curl.sh` | tests, arrêt, démonstration |

## Secrets et configuration

- Aucun mot de passe ni jeton dans le code ni dans git : **`.env` est ignoré** (`.gitignore`) et
  `.env.example` ne contient que des `PASSWORD_<NOM>`.
- `JWT_SECRET` n'a **plus de valeur par défaut** dans `security.py` (le kit en avait une) : si le secret
  manque ou fait moins de 32 caractères, l'API refuse de démarrer.
- Les ports viennent du `.env` (`API_PORT`) ; le port de la base n'est **pas** publié.
- Healthchecks : `db` (`pg_isready`) et `api` (`GET /health`) ; l'API n'attend que la base « healthy ».

## Ce qui a été fait, checkpoint par checkpoint

| CP | Fichier | Travail | Résultat |
|---|---|---|---|
| 1 | `api/app/security.py` | `hash_password`, `verify_password` (Argon2id via `pwdlib`) | 3 passed |
| 2 | `security.py`, `routers/auth.py` | `create_access_token` (sub, role, iat, exp), `login` | +6 passed |
| 3 | `security.py`, `books.py`, `rentals.py` | `get_current_user`, `require_admin`, `X-User-Id` supprimé, 404 pour la location d'autrui | +8 passed |
| 4 | `tests/test_cp4_attacks.py` | 5 attaques, prédictions ci-dessous | +5 passed |
| 5 | `tests/test_cp5_mine.py` | 3 tests écrits, `skip` retirés | **29 passed** au total |

Preuve : `docs/pytest_29_passed.txt` (29 passed) et `docs/hash_demo_output.txt`.

Note sur le kit : l'indice du CP3 écrit `user.role is not "admin"` ; j'ai utilisé `!=` (`is` compare l'identité
de l'objet, pas le contenu d'une chaîne).

## Réponses

### CP1 – Mots de passe

**(a) Combien de fois plus lent ?** Sur ma mesure (`docs/hash_demo_output.txt`) : SHA-256 ≈ 1 046 031
essais/s, Argon2id ≈ 10 essais/s, soit environ **100 000 fois plus lent** (l'ordre de grandeur varie de
10⁴ à 10⁶ selon la machine et sa charge). C'est voulu : si la base fuit, l'attaquant ne peut tester que
quelques mots de passe par seconde et par cœur, au lieu de millions.

**(b) Pourquoi deux hashes différents, et pourquoi `verify` marche quand même ?** Chaque `hash()` tire un
**sel aléatoire** et le range *dans* la chaîne (`$argon2id$v=19$m=…,t=…,p=…$sel$hash`). Même mot de passe →
sel différent → hash différent (les tables arc-en-ciel deviennent inutiles). `verify()` relit le sel et les
paramètres dans la chaîne stockée, recalcule le hash du mot de passe proposé et compare.

**(c) `m=65536,t=3,p=4` ?** `m` = mémoire utilisée par calcul : 65 536 Kio = **64 Mio** (Argon2 est
« memory-hard » : les GPU et circuits dédiés n'ont plus d'avantage) ; `t` = **3 passes** sur cette mémoire ;
`p` = **4 voies** de parallélisme (threads). `v=19` est la version 1.3 d'Argon2.

### CP2 – Register, login, JWT

**(a) Je lis le payload sans le secret : que peut-on mettre dans un JWT ?** Un JWT est **signé, pas chiffré** :
le payload est du base64url lisible par quiconque tient le jeton. On n'y met donc rien de secret (ni mot de
passe, ni donnée personnelle sensible) : seulement `sub`, `role`, `iat`, `exp`. La signature garantit
l'**intégrité** (personne ne peut modifier le contenu sans `JWT_SECRET`), pas la confidentialité.

**(b) Pourquoi le même message pour e-mail inconnu et mauvais mot de passe ?** Pour ne pas révéler quels
comptes existent (énumération d'utilisateurs, OWASP API2). Limite connue : le cas « e-mail inconnu » ne calcule
pas de hash Argon2 et répond donc un peu plus vite ; en production on vérifierait un hash factice pour égaliser
les temps de réponse.

**(c) `admin@bookandride.lu` : quel rôle, pourquoi ?** Rôle **`admin`**, parce que cet e-mail est dans
`ADMIN_EMAILS` (`.env`) et que `register()` décide du rôle côté serveur. `role` n'est volontairement pas dans
`RegisterIn` : sinon n'importe qui s'inscrirait avec `"role": "admin"` (assignation de masse). Faiblesse du
labo : le premier qui s'inscrit avec cette adresse devient admin ; en production on créerait l'admin par un
script d'initialisation.

### CP3 – Qui refuse quoi

| Requête | Code | Pourquoi |
|---|---|---|
| `GET /auth/me` sans jeton | 401 | on ne sait pas qui appelle |
| `POST /books` sans jeton | 401 | idem (authentification d'abord) |
| `POST /books` avec le jeton d'Alice (rôle `user`) | 403 | on sait qui c'est, il n'a pas le droit |
| `POST /rentals/stop` d'une location d'Alice par Bob | 404 | on ne confirme même pas que l'id existe |
| `GET /rentals` par Bob | 200, liste vide | le filtre ne montre que ses propres locations (admin : toutes) |
| `X-User-Id: 99` + jeton d'Alice | ignoré | l'identité vient du jeton, jamais d'un en-tête que le client écrit |

### CP4 – Attaques (prédictions, puis vérifiées par `pytest -q tests/test_cp4_attacks.py` : 5 passed)

| # | Attaque | Code | Ce qui l'arrête (`api/app/security.py`) |
|---|---|---|---|
| 1 | `role: admin` dans le payload, ancienne signature gardée | 401 | `jwt.decode(...)` ligne 62 : signature ≠ nouveau contenu (`InvalidSignatureError`), attrapée ligne 84 → `raise UNAUTHORIZED` ligne 85 |
| 2 | jeton non signé `"alg": "none"` | 401 | `algorithms=[JWT_ALGORITHM]` ligne 62 : `none` n'est pas autorisé (`InvalidAlgorithmError`) |
| 3 | signé avec un secret deviné | 401 | ligne 62 : signature ≠ celle calculée avec le vrai `JWT_SECRET` |
| 4 | `exp` dépassé d'une heure | 401 | ligne 62 : PyJWT vérifie `exp` (`ExpiredSignatureError`) |
| 5 | signature valide, mais l'utilisateur 42 n'existe pas | 401 | `if user is None: raise UNAUTHORIZED` lignes 86-87 |

**(a) Quelle attaque passerait sans `algorithms=` ?** J'ai testé : avec PyJWT 2.x, omettre `algorithms=` fait
échouer le décodage (`DecodeError`), donc la bibliothèque protège par défaut. Mais si le code se fiait à
l'`alg` écrit dans le jeton (anciennes bibliothèques, ou `algorithms=["none"]`), c'est l'**attaque 2**
(`alg: none`) qui passerait : le jeton non signé serait décodé comme admin (je l'ai vérifié). Même famille :
la confusion d'algorithme RS256/HS256.

**(b) L'attaque 5 : quand arrive-t-elle en vrai ?** Quand un compte est supprimé (ou la base réinitialisée avec
`down -v`) alors que ses jetons n'ont pas expiré ; ou quand un autre environnement (test, préproduction)
partage le même `JWT_SECRET` et émet des jetons pour des ids qui n'existent pas ici.

**(c) Jeton volé : combien de temps, comment raccourcir ?** Jusqu'à `exp`, soit **30 minutes**
(`JWT_EXPIRE_MIN`) : un JWT sans état ne se révoque pas. Pour raccourcir : jeton d'accès court (5 min) +
*refresh token* révocable en base ; liste de refus de `jti` ou `token_version` dans `users` ; HTTPS partout ;
cookie `HttpOnly` côté navigateur ; en urgence, changer `JWT_SECRET` (invalide tous les jetons).

### Questions de bilan

1. **401 vs 403.** 401 : `POST /books` sans jeton (« qui es-tu ? »). 403 : Alice, connectée, fait `POST /books`
   (« je te connais, mais tu n'as pas le droit »).
2. **Pourquoi `password_hash` et Argon2id, pas SHA-256 ?** Si la base fuit, un hash ne se « déchiffre » pas
   et on n'y trouve pas le mot de passe. SHA-256 est trop rapide (≈ 1 million d'essais/s ici) ; Argon2id est lent,
   salé et gourmand en mémoire (≈ 10 essais/s ici).
3. **Que contient mon JWT, qui le lit, qui le crée ?** `sub` (id), `role`, `iat`, `exp`. **Tout détenteur** peut le
   lire (non chiffré). Seul le serveur, avec `JWT_SECRET`, peut en créer un valide.
4. **Pourquoi 404 et pas 403 pour Bob ?** Un 403 confirmerait que cette location existe et appartient à
   quelqu'un d'autre : fuite d'information et aide à l'énumération d'ids (BOLA/IDOR, OWASP API1).
5. **« Sign in with Google ».** Flux **Authorization Code + PKCE** avec OpenID Connect : Book&Ride est le client,
   Google le serveur d'autorisation. On reçoit un `id_token` (JWT) dont on vérifie signature (clés publiques JWKS de
   Google), `iss`, `aud` et `exp`. En base : une ligne `users` liée au `sub` Google (+ e-mail, rôle), **sans mot de
   passe** (`password_hash` deviendrait facultatif), puis on émet son propre JWT ; il faut aussi enregistrer l'URL
   de redirection et garder `client_id`/`client_secret` dans `.env`.

## Limites de cette vérification

- Le code Python a été testé (29 tests, Python 3.10, base SQLite) et la démo guidée a été jouée contre l'API
  lancée localement.
- **Non testé ici : Docker** (`docker-compose.yml`, healthchecks, `start.sh` jusqu'au bout) : Docker n'était
  pas disponible dans mon environnement. La syntaxe des scripts a été vérifiée, ainsi que leurs chemins
  d'échec (port occupé, port invalide, Docker absent).
