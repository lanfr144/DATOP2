#!/usr/bin/env bash
# Démo expliquée des checkpoints 2, 3, 4 et 5 : pour chaque requête on affiche la PRÉDICTION puis la RÉPONSE réelle.
# L'API doit tourner (bash scripts/start.sh). Variable optionnelle : BASE_URL (défaut http://localhost:<API_PORT du .env>).
cd "$(dirname "$0")/.." || exit 1
port="$(grep -E '^API_PORT=' .env 2>/dev/null | cut -d= -f2- | tr -d '[:space:]\r')"
BASE="${BASE_URL:-http://localhost:${port:-8083}}"
bad=0
say() { printf '\n\033[1m### %s\033[0m\n' "$*"; }
# t "prédiction (code format)" "code attendu" curl-args...   -> affiche, compare le code
t() { local pred="$1" want="$2"; shift 2
  echo "   prédiction : $pred"
  local out code ctype
  out="$(curl -s -D /tmp/h.$$ -o /tmp/b.$$ -w '%{http_code}' "$@")"; code="$out"
  ctype="$(grep -i '^content-type:' /tmp/h.$$ | tr -d '\r' | cut -d' ' -f2- | head -1)"
  echo "   réponse    : $code  ${ctype:-(pas de corps)}"
  grep -i '^location:' /tmp/h.$$ | tr -d '\r' | sed 's/^/   en-tête    : /'
  head -c 300 /tmp/b.$$ | sed 's/^/   corps       /'; echo
  if [ "$code" = "$want" ]; then echo "   -> conforme à la prédiction"; else echo "   -> DIFFÉRENT (attendu $want)"; bad=1; fi
  rm -f /tmp/h.$$ /tmp/b.$$; }
curl -s --max-time 5 -o /dev/null "$BASE/health" || { echo "L'API ne répond pas sur $BASE"; exit 1; }
J='Content-Type: application/json'; X='Content-Type: application/xml'

say "CP2-1  JSON en entrée, JSON en sortie : c'est la création du livre n°1"
t "201 Created, JSON, en-tête Location: /books/1" 201 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"Frank Herbert","price":12.5,"stock":3}'
say "CP2-2  XML en entrée, JSON demandé en sortie"
t "201, JSON : le texte XML <price>9.9</price> est converti en nombre (validation « lax » pour XML)" 201 -X POST "$BASE/books" -H "$X" -H "Accept: application/json" -d '<book><title>Neuromancer</title><author>William Gibson</author><price>9.9</price></book>'
say "CP2-3  lire le livre 1 en XML, puis YAML, puis sans Accept (curl envoie */*)"
t "200, XML" 200 "$BASE/books/1" -H "Accept: application/xml"
t "200, YAML" 200 "$BASE/books/1" -H "Accept: application/yaml"
t "200, JSON (*/* -> format par défaut)" 200 "$BASE/books/1"
say "CP2-4  préférences : XML a q=1 (par défaut), JSON seulement q=0.5"
t "200, XML (q=1 bat q=0.5)" 200 "$BASE/books/1" -H "Accept: application/json;q=0.5, application/xml"
say "CP2-5  un format qu'on ne sait pas PRODUIRE (Accept) puis un format qu'on ne sait pas LIRE (Content-Type)"
t "406 Not Acceptable (négocié AVANT toute écriture)" 406 "$BASE/books/1" -H "Accept: application/pdf"
t "415 Unsupported Media Type" 415 -X POST "$BASE/books" -H "Content-Type: text/csv" -d "Dune;Herbert;12.5"
say "CP2-6  JSON cassé"
t "400 Bad Request (« Body is not valid application/json »)" 400 -X POST "$BASE/books" -H "$J" -d '{"title": "Dune",'
say "CP2-7  toute la collection en XML"
t "200, <books><book>…</book><book>…</book></books>" 200 "$BASE/books" -H "Accept: application/xml"

say "CP3  quatre corps JSON invalides : on lit la LOCALISATION (loc) de chaque erreur"
t "422, loc = [price] : '12.5' est une chaîne, pas un nombre (JSON = strict)" 422 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"Frank Herbert","price":"12.5"}'
t "422, loc = [author] : trop court (min_length=1)" 422 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"","price":12.5}'
t "422, loc = [genre] : champ interdit (extra=forbid)" 422 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"Frank Herbert","price":12.5,"genre":"SF"}'
t "422, loc = [price] : null n'est pas un nombre" 422 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"Frank Herbert","price":null}'
echo; echo "   Le premier corps, mais en XML : <price>12.5</price> est du TEXTE, Pydantic le convertit (validation lax)"
t "201 : accepté (XML n'a pas de types, donc validation « lax »)" 201 -X POST "$BASE/books" -H "$X" -d '<book><title>Dune</title><author>Frank Herbert</author><price>12.5</price></book>'
say "CP3  le champ isbn (978/979 + 10 chiffres)"
t "201 : ISBN valide en JSON" 201 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"Frank Herbert","price":12.5,"isbn":"9780441172719"}'
t "201 : le même ISBN en XML" 201 -X POST "$BASE/books" -H "$X" -d '<book><title>Dune</title><author>Frank Herbert</author><price>12.5</price><isbn>9780441172719</isbn></book>'
t "422, loc = [isbn]" 422 -X POST "$BASE/books" -H "$J" -d '{"title":"Dune","author":"Frank Herbert","price":12.5,"isbn":"12345"}'
t "422 : en YAML un ISBN SANS guillemets est un ENTIER (piège : écrire isbn: \"9780441172719\")" 422 -X POST "$BASE/books" -H 'Content-Type: application/yaml' --data-binary $'title: Dune\nauthor: Frank Herbert\nprice: 12.5\nisbn: 9780441172719\n'

say "CP4  /convert : n'importe quel format en entrée, n'importe lequel en sortie, SANS validation"
t "200, XML : <book><title>Dune</title><price>12.5</price></book>" 200 -X POST "$BASE/convert?to=xml" -H "$J" -d '{"book": {"title": "Dune", "price": 12.5}}'
t "200, YAML : book: {title: Dune}" 200 -X POST "$BASE/convert?to=yaml" -H "$X" -d '<book><title>Dune</title></book>'
t "200, JSON : {\"title\": \"Dune\", \"price\": 12.5}" 200 -X POST "$BASE/convert?to=json" -H 'Content-Type: application/yaml' --data-binary $'title: Dune\nprice: 12.5\n'
t "400 : cible inconnue (csv)" 400 -X POST "$BASE/convert?to=csv" -H "$J" -d '{"a": 1}'

say "CP5  la « billion laughs » en petit : une entité qui en contient d'autres"
t "400 « XML with DTD or entities is not allowed » : la garde forbid_dtd=True dans parse_body()" 400 -X POST "$BASE/books" -H "$X" -d '<?xml version="1.0"?><!DOCTYPE b [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]><book><title>&b;</title><author>x</author><price>1</price></book>'
echo; [ "$bad" = 0 ] && echo "Toutes les prédictions sont confirmées." || { echo "Au moins une réponse diffère de la prédiction."; exit 1; }
