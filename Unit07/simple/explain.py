"""Démo EXPLIQUÉE à l'écran : on suit un mot de passe, puis un jeton, de l'inscription à l'attaque.

Lancer :   docker compose run --rm api python explain.py      (ou : bash scripts/explain.sh)
Aucun serveur n'est nécessaire : on appelle l'application directement (TestClient).
Le secret utilisé ici est tiré au hasard à chaque exécution et jamais affiché.
"""
import base64
import json
import os
import secrets

os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(32))       # secret jetable pour la démo
os.environ.setdefault("ADMIN_EMAILS", "admin@bookandride.lu")

import jwt
from fastapi.testclient import TestClient

from app import USERS, app, password_hash

client = TestClient(app)
PWD = "Correct-Horse-42"


def step(n, title):
    print(f"\n\033[1m=== {n}. {title} ===\033[0m")


def decode_part(part):                                               # base64url -> dict (sans aucun secret !)
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


step(1, "Le mot de passe est transformé en HASH (Argon2id)")
h = password_hash.hash(PWD)
print("   hash 1 :", h[:60], "...")
print("   hash 2 :", password_hash.hash(PWD)[:60], "...")
print("   -> deux hashes différents pour le MÊME mot de passe : c'est le SEL aléatoire.")
print("   -> $argon2id$v=19$m=65536,t=3,p=4$<sel>$<hash> : tout ce qu'il faut pour vérifier est dans la chaîne.")
print("   verify(bon mot de passe)    =", password_hash.verify(PWD, h))
print("   verify(mauvais mot de passe) =", password_hash.verify("mauvais-mot-de-passe", h))

step(2, "Inscription : le serveur garde le hash, pas le mot de passe")
r = client.post("/register", json={"email": "alice@example.com", "password": PWD})
print("   réponse :", r.status_code, r.json(), "<- ni mot de passe ni hash")
print("   en mémoire :", {k: v["password_hash"][:20] + "..." for k, v in USERS.items()})

step(3, "Login : bon mot de passe -> jeton JWT signé")
token = client.post("/login", json={"email": "alice@example.com", "password": PWD}).json()["access_token"]
header, payload, signature = token.split(".")
print("   jeton = en-tête . contenu . signature")
print("   en-tête :", decode_part(header))
print("   contenu :", decode_part(payload), "<- lisible par TOUT le monde (signé, pas chiffré)")
print("   signature :", signature[:15], "... <- seul le serveur (JWT_SECRET) peut la produire")

step(4, "401 = je ne sais pas qui tu es / 200 = jeton valide")
print("   GET /me sans jeton :", client.get("/me").status_code)
print("   GET /me avec jeton :", client.get("/me", headers={"Authorization": f"Bearer {token}"}).status_code)

step(5, "403 = je sais qui tu es, mais ce n'est pas permis")
print("   GET /admin avec le jeton d'Alice (rôle user) :", client.get("/admin", headers={"Authorization": f"Bearer {token}"}).status_code)
adm = client.post("/register", json={"email": "admin@bookandride.lu", "password": PWD}).json()
atok = client.post("/login", json={"email": "admin@bookandride.lu", "password": PWD}).json()["access_token"]
print("   inscription de admin@bookandride.lu -> rôle :", adm["role"], "(son e-mail est dans ADMIN_EMAILS)")
print("   GET /admin avec le jeton admin :", client.get("/admin", headers={"Authorization": f"Bearer {atok}"}).status_code)

step(6, "Attaque : Alice se donne le rôle admin dans le contenu du jeton")
forged_payload = base64.urlsafe_b64encode(json.dumps({**decode_part(payload), "role": "admin"}).encode()).rstrip(b"=").decode()
forged = f"{header}.{forged_payload}.{signature}"                    # nouveau contenu, ANCIENNE signature
print("   GET /admin avec le jeton modifié :", client.get("/admin", headers={"Authorization": f"Bearer {forged}"}).status_code,
      "<- la signature ne correspond plus au contenu")
try:
    jwt.decode(forged, os.environ["JWT_SECRET"], algorithms=["HS256"])
except jwt.InvalidTokenError as e:
    print("   PyJWT dit :", type(e).__name__)

print("\nFin. Pour comprendre le code : ouvre app.py (≈ 80 lignes utiles, tout est commenté).")
