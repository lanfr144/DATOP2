# ADR-004: Unifier Book&Ride (Unit 03 + Unit 04 + Unit 07 + paquet Python)

## Status
Accepted - 2026-12-09

## Context
Trois évolutions de Book&Ride avaient été faites séparément et ne s'emboîtaient pas :

| Source | Apporte | Problème pour les assembler |
|---|---|---|
| Unit 03 `bookandride/` | monolithe modulaire, PostgreSQL, prix plafonné **par jour** (stretch goal) | pas d'authentification, pas de passerelle |
| Unit 04 `bookandride/` | passerelle NGINX (débit, erreurs JSON, photos), clés d'API, microservice `rentals` + 2ᵉ base, photos, import/export, vue base, métriques, interface Streamlit | l'identité = une clé d'API partagée mise en `X-User-Id` par la passerelle |
| Unit 07 `enonce/` et `python-package/` | JWT + Argon2id, rôles, propriété des locations, API installée comme **paquet** (`pip install .`) | bâti sur le monolithe de départ : pas de passerelle, pas de photos, pas de plafond par jour, pas de `/rentals/me` |

Deux manières de dire « qui est l'utilisateur » ne peuvent pas coexister : une clé d'API identifie une *application* (la même clé pour tous
ses utilisateurs), un JWT identifie une *personne* et porte son rôle.

## Decision
Le projet unifié (`bookandride-unified/`) prend le **paquet de l'Unit 07 comme base** et y ajoute le reste :

1. **Un seul service API**, monolithe modulaire (`bookandride_api` : routeurs `auth`, `books`, `bikes`, `rentals`, `admin`) et **une seule base PostgreSQL**.
   Le découpage en microservice `rentals` + base séparée de l'Unit 04 était un exercice d'architecture ; il est abandonné ici (voir ADR-001 : transactions
   et jointures simples, un seul déploiement). On peut le refaire plus tard si la location doit monter en charge seule.
2. **Identité = jeton JWT**, vérifié par l'API. Les clés d'API et l'en-tête `X-User-Id` de la passerelle disparaissent ; l'API ne fait confiance à aucun en-tête
   écrit par le client (un `X-User-Id: 99` est ignoré, testé par `demo_curl.sh`).
3. **Autorisations** : lecture publique (livres, vélos, export des livres) ; écriture réservée au rôle **admin** (créer/modifier/supprimer un livre, photos,
   import, vue de la base) ; locations réservées à leur propriétaire (404 pour les autres, un admin peut tout voir).
4. **La passerelle NGINX reste** (Unit 04) mais ne fait plus d'authentification : routage, limite de débit (429), erreurs JSON, taille maximale des envois,
   fichiers `/photos/` servis en lecture seule, routes inconnues refusées. `/metrics` n'est jamais routé.
5. **Prix** : plafond de 12 € **par jour de 24 h** (Unit 03, stretch goal), à la place du plafond global du paquet.
6. **Reprises de l'Unit 04** : photos de livres et de vélos (ADR-003), import/export JSON et XML (défense XXE avec `defusedxml`), export de mes locations, `/rentals/me`,
   vue de la base (admin, hashes masqués), métriques Prometheus (label = modèle de route, pas l'URL), sauvegarde/restauration.
7. **Projet à part** : nom Compose `bookandride-unified`, volumes à lui, aucun conflit avec les Unit 03/04/07. Un seul port publié : `GATEWAY_PORT` (lu dans `.env`).

## Consequences
+ Un seul projet cohérent, testable en entier (41 tests sur SQLite), qui sert de base à l'Unit 08 (métriques, WebSocket, Grafana, alertes).
+ La sécurité est au bon endroit : l'identité est prouvée par une signature, pas supposée par un en-tête.
- L'API n'est plus publiée seule : un test direct sur l'API se fait via la passerelle ou `docker compose exec api`.
- La première personne qui s'inscrit avec un e-mail de `ADMIN_EMAILS` devient admin : choisir un e-mail non devinable hors du cours.
- La passerelle ne vérifie plus rien d'identité : si l'API est jamais publiée par erreur, rien ne la protège en amont (le JWT reste vérifié par l'API).
- Non repris pour l'instant : l'interface Streamlit de l'Unit 04 (elle utilise des clés d'API ; à porter vers login JWT), le conteneur Prometheus (Unit 08).
