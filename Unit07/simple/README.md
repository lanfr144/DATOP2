# Unit 07 - Authentification & sécurité - version SIMPLE

Objectif : **comprendre** en 10 minutes les trois mécanismes de l'unité, avec le minimum de code
(`app.py`, environ 80 lignes utiles, entièrement commentées). La version complète qui répond à
l'énoncé (PostgreSQL, rôles, propriété des locations, 29 tests, réponses CP1-CP5) est dans `../enonce/`.

| Idée | Où dans `app.py` | Ce qu'il faut retenir |
|---|---|---|
| 1. Mot de passe -> **hash** Argon2id | `register` | On stocke l'empreinte (lente, avec sel), jamais le mot de passe. |
| 2. Login -> **jeton JWT** signé | `login` | Le jeton est lisible mais infalsifiable (signature HS256 avec `JWT_SECRET`). |
| 3. **401 / 403** | `current_user`, `admin_only` | 401 = identité inconnue ; 403 = identité connue mais droit refusé. |

## Démarrage (Docker uniquement : rien à installer d'autre)

```bash
bash scripts/start.sh      # 1) Docker présent ? 2) .env créé (secret aléatoire) ? 3) port libre ? 4) build + healthcheck
bash scripts/explain.sh    # démo expliquée à l'écran, étape par étape (sans serveur)
bash scripts/test.sh       # 7 tests pytest dans le conteneur  (attendu : 7 passed)
bash scripts/stop.sh       # arrêt
```

* `start.sh` s'arrête à la première étape en échec ; si le conteneur n'est pas `healthy`, il exécute `docker compose down` (on arrête tout).
* Swagger : `http://localhost:<API_PORT>/docs` -> bouton **Authorize** -> colle l'`access_token` (sans le mot « Bearer »).
* Le port vient de `.env` (`API_PORT`, 8081 par défaut ; la version `enonce` utilise 8080, les deux peuvent tourner ensemble).

## Secrets

* `.env.example` (commité) ne contient que des modèles : `JWT_SECRET=PASSWORD_JWT_SECRET`.
* `scripts/gen_env.sh` crée `.env` en remplaçant chaque `PASSWORD_xxx` par une valeur aléatoire ; `.env` est ignoré par git et exclu du zip et de l'image Docker.
* Sans `JWT_SECRET` (ou < 32 caractères), l'application refuse de démarrer : pas de secret par défaut.

## Ce que montre la démo (`explain.py`)

1. Deux hashes différents pour le même mot de passe (sel aléatoire) et `verify` vrai/faux.
2. L'inscription ne renvoie jamais le hash.
3. Un jeton décodé : en-tête, contenu (`sub`, `role`, `iat`, `exp`), signature.
4. `/me` : 401 sans jeton, 200 avec.
5. `/admin` : 403 pour un utilisateur, 200 pour l'admin (e-mail listé dans `ADMIN_EMAILS`).
6. Attaque : on modifie `role` dans le jeton sans changer la signature -> 401 (`InvalidSignatureError`).

## Limites volontaires (voir `../enonce/` pour la version complète)

* Base en mémoire : les comptes disparaissent au redémarrage.
* Pas de rôle stocké en base ni de propriété des ressources (BOLA) : c'est l'objet de la version `enonce`.
* Pas de limitation des tentatives de connexion ni de révocation de jeton.
* Testé ici sans Docker (non disponible dans cet environnement) : tests, démo et scripts ont été exécutés
  en local avec Python 3.10 ; `docker compose up`, le healthcheck et `start.sh` jusqu'au bout restent à lancer chez toi.
