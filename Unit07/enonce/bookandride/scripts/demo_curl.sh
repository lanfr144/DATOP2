#!/usr/bin/env bash
# Démo guidée de l'API (l'API doit tourner : scripts/start.sh). Chaque étape explique ce qu'on voit.
# Variable optionnelle : BASE_URL (par défaut http://localhost:<API_PORT du .env>)
cd "$(dirname "$0")/.." || exit 1
port="$(grep -E '^API_PORT=' .env 2>/dev/null | cut -d= -f2- | tr -d '[:space:]\r')"
BASE_URL="${BASE_URL:-http://localhost:${port:-8080}}"
H='Content-Type: application/json'
say() { printf '\n\033[1m### %s\033[0m\n' "$1"; }
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
curl -s "$BASE_URL/health" >/dev/null || { echo "L'API ne répond pas sur $BASE_URL"; exit 1; }
email="demo$RANDOM@example.com"; pwd="Correct-Horse-42"

say "1. Inscription : on envoie le mot de passe UNE fois ; le serveur ne garde que son hash Argon2id"
curl -s -X POST "$BASE_URL/auth/register" -H "$H" -d "{\"email\": \"$email\", \"password\": \"$pwd\"}"; echo
echo "   -> la réponse n'a ni mot de passe ni hash (UserOut filtre la sortie)."

say "2. Login : mot de passe contre un JWT signé, valable JWT_EXPIRE_MIN minutes"
TOKEN="$(curl -s -X POST "$BASE_URL/auth/login" -H "$H" -d "{\"email\": \"$email\", \"password\": \"$pwd\"}" \
        | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')"
echo "   jeton (début) : ${TOKEN:0:30}...   (le jeton complet n'est pas affiché)"
echo "   Un JWT est SIGNÉ, pas chiffré : n'importe qui peut lire son contenu :"
echo "   payload = $(echo "$TOKEN" | cut -d. -f2 | tr '_-' '/+' | { read -r p; printf '%s' "$p$(printf '=%.0s' 1 2 3)" | base64 -d 2>/dev/null; })"

say "3. Mauvais mot de passe et e-mail inconnu : MÊME réponse (pas d'énumération des comptes)"
curl -s -X POST "$BASE_URL/auth/login" -H "$H" -d "{\"email\": \"$email\", \"password\": \"mauvais-mot-de-passe\"}"; echo
curl -s -X POST "$BASE_URL/auth/login" -H "$H" -d '{"email": "inconnu@example.com", "password": "mauvais-mot-de-passe"}'; echo

say "4. 401 = on ne sait pas QUI tu es (pas de jeton)  /  avec jeton : 200"
echo "   GET /auth/me sans jeton  -> $(code "$BASE_URL/auth/me")"
echo "   GET /auth/me avec jeton  -> $(code "$BASE_URL/auth/me" -H "Authorization: Bearer $TOKEN")"

say "5. 403 = on sait qui tu es mais tu n'as pas le droit (créer un livre exige le rôle admin)"
echo "   POST /books sans jeton   -> $(code -X POST "$BASE_URL/books" -H "$H" -d '{"title":"Dune","author":"F. Herbert","stock":2}')  (401)"
echo "   POST /books avec jeton   -> $(code -X POST "$BASE_URL/books" -H "$H" -H "Authorization: Bearer $TOKEN" -d '{"title":"Dune","author":"F. Herbert","stock":2}')  (403)"

say "6. L'en-tête X-User-Id ne sert plus à rien : l'identité vient du jeton"
curl -s -X POST "$BASE_URL/rentals/start" -H "$H" -H "Authorization: Bearer $TOKEN" -H "X-User-Id: 99" -d "{\"bike_id\": \"BIKE-$((RANDOM % 90 + 10))\"}"; echo
echo "   Mes locations (user_id = mon id, pas 99) :"; curl -s "$BASE_URL/rentals" -H "Authorization: Bearer $TOKEN"; echo

say "7. Attaque : on modifie le payload (role=admin) en gardant l'ancienne signature"
h="$(echo "$TOKEN" | cut -d. -f1)"; s="$(echo "$TOKEN" | cut -d. -f3)"
forged_payload="$(printf '{"sub":"1","role":"admin"}' | base64 | tr -d '=\n' | tr '+/' '-_')"
echo "   GET /auth/me avec jeton falsifié -> $(code "$BASE_URL/auth/me" -H "Authorization: Bearer $h.$forged_payload.$s")  (401 : la signature ne correspond plus)"
echo
echo "Fin de la démo."
