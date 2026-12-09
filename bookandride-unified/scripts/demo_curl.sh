#!/usr/bin/env bash
# Démo guidée à travers la PASSERELLE (le projet doit tourner : scripts/start.sh). Chaque étape explique ce qu'on voit.
# Variable optionnelle : BASE_URL (par défaut http://localhost:<GATEWAY_PORT du .env>)
cd "$(dirname "$0")/.." || exit 1
port="$(grep -E '^GATEWAY_PORT=' .env 2>/dev/null | cut -d= -f2- | tr -d '[:space:]\r')"
BASE_URL="${BASE_URL:-http://localhost:${port:-8000}}"
H='Content-Type: application/json'
say() { printf '\n\033[1m### %s\033[0m\n' "$1"; }
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
curl -s "$BASE_URL/health" >/dev/null || { echo "La passerelle ne répond pas sur $BASE_URL"; exit 1; }
email="demo$RANDOM@example.com"; pwd="Correct-Horse-42"

say "1. La passerelle répond elle-même, puis relaie la santé de l'API"
curl -s "$BASE_URL/health"; echo; curl -s "$BASE_URL/api/health"; echo

say "2. Inscription puis login : un JWT signé (jamais le mot de passe ni son hash dans une réponse)"
curl -s -X POST "$BASE_URL/auth/register" -H "$H" -d "{\"email\": \"$email\", \"password\": \"$pwd\"}"; echo
TOKEN="$(curl -s -X POST "$BASE_URL/auth/login" -H "$H" -d "{\"email\": \"$email\", \"password\": \"$pwd\"}" \
        | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')"
echo "   jeton (début) : ${TOKEN:0:30}...   (le jeton complet n'est pas affiché)"

say "3. Lecture publique, écriture réservée : 401 sans jeton, 403 pour un utilisateur normal"
echo "   GET  /books                -> $(code "$BASE_URL/books")  (public)"
echo "   POST /books sans jeton     -> $(code -X POST "$BASE_URL/books" -H "$H" -d '{"title":"Dune","author":"F. Herbert","stock":2}')  (401)"
echo "   POST /books avec jeton     -> $(code -X POST "$BASE_URL/books" -H "$H" -H "Authorization: Bearer $TOKEN" -d '{"title":"Dune","author":"F. Herbert","stock":2}')  (403 : il faut le rôle admin)"

say "4. Louer un vélo : l'identité vient du jeton, l'en-tête X-User-Id est ignoré (ancienne passerelle de l'Unit 04)"
curl -s -X POST "$BASE_URL/rentals/start" -H "$H" -H "Authorization: Bearer $TOKEN" -H "X-User-Id: 99" -d "{\"bike_id\": \"BIKE-$((RANDOM % 90 + 10))\"}"; echo
echo "   Mes locations (user_id = mon id, pas 99) :"; curl -s "$BASE_URL/rentals/me" -H "Authorization: Bearer $TOKEN"; echo

say "5. La passerelle ferme ce qui n'est pas public"
echo "   GET /metrics               -> $(code "$BASE_URL/metrics")  (404 : interne, lu par Prometheus sur le réseau Docker)"
echo "   GET /nimporte-quoi         -> $(code "$BASE_URL/nimporte-quoi")  (404 JSON de la passerelle)"
echo "   GET /admin/database        -> $(code "$BASE_URL/admin/database")  (401 : rôle admin requis)"

say "6. Limite de débit : 60 requêtes d'affilée sur /health de l'API (RATE_LIMIT + RATE_BURST du .env)"
codes="$(for _ in $(seq 60); do code "$BASE_URL/api/health"; echo; done | sort | uniq -c | tr '\n' ' ')"
echo "   résultat : $codes  (429 = Too Many Requests)"
echo
echo "Fin de la démo. Pour le rôle admin (photos, import, vue de la base) : inscris-toi avec l'e-mail de ADMIN_EMAILS dans Swagger."
