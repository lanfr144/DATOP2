#!/usr/bin/env bash
# Exercice 3 A (terminal) : provoquer les codes avec curl -i.
#   bash scripts/ex3_curl.sh                       -> status_lab local (http://localhost:8090)
#   bash scripts/ex3_curl.sh https://httpbin.org   -> le vrai httpbin (si internet) ; la 3e commande utilise alors JSONPlaceholder
# Pour chaque commande : (1) prédire le code, (2) repérer la ligne de statut et 2 en-têtes, (3) chercher l'en-tête Allow.
BASE="${1:-http://localhost:8090}"
JP="${2:-$BASE}"                    # JSONPlaceholder : par défaut le serveur local imite /posts/{id}
[ "$BASE" = "https://httpbin.org" ] && JP="https://jsonplaceholder.typicode.com"
say() { printf '\n\033[1m### %s\033[0m\n' "$*"; }
run() { echo "\$ curl -i $*"; curl -sS -i --max-time 10 "$@" | sed 's/\r$//' | head -12; }
curl -s --max-time 5 -o /dev/null "$BASE/get" 2>/dev/null || { echo "Le serveur $BASE ne répond pas (bash status_lab/scripts/start.sh ?)"; exit 1; }

say "1. GET /status/418  -> prévision : 418 (« I'm a teapot ») : code 4xx = c'est la requête qui est « fausse »"
run "$BASE/status/418"
say "2. DELETE /get  -> prévision : 405 Method Not Allowed ; l'en-tête Allow dit quelles méthodes la route accepte"
run -X DELETE "$BASE/get"
say "3. GET /posts/999999  -> prévision : 404 ; corps {} (JSONPlaceholder renvoie un objet vide)"
run "$JP/posts/999999"
say "Réponse à « quelle réponse a un en-tête Allow ? » : celle du 405 (commande 2)."
