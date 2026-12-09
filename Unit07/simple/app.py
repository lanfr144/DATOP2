"""Unit 07 - version SIMPLE : toute la sécurité tient dans ce fichier.

Trois idées à comprendre (dans cet ordre) :

  1. MOT DE PASSE -> HASH.   On ne garde jamais le mot de passe, seulement son empreinte
                             Argon2id (lente, avec un sel aléatoire).
  2. LOGIN -> JETON (JWT).   Si le mot de passe est bon, le serveur remet un jeton SIGNÉ.
                             Le client le présente ensuite à chaque requête.
  3. ROUTE -> CONTRÔLES.     Avant d'exécuter une route, une "dépendance" vérifie le jeton
                             (401 si on ne sait pas qui appelle) puis le rôle (403 si interdit).

La "base de données" est un simple dictionnaire en mémoire : elle est vide à chaque redémarrage.
"""
import os
from datetime import datetime, timedelta, timezone

import jwt                                              # PyJWT : fabrique et vérifie les jetons
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash                         # hachage Argon2id
from pydantic import BaseModel, Field

# --- Configuration : tout vient de l'environnement (.env), rien n'est écrit dans le code ----------
JWT_SECRET = os.getenv("JWT_SECRET", "")
if len(JWT_SECRET) < 32:                                # un secret court se devine en quelques secondes
    raise RuntimeError("JWT_SECRET manquant ou < 32 caractères : lance scripts/gen_env.sh")
JWT_EXPIRE_MIN = int(os.getenv("JWT_EXPIRE_MIN", "30"))
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}

password_hash = PasswordHash.recommended()              # Argon2id, sel aléatoire inclus
bearer = HTTPBearer(auto_error=False)                   # lit l'en-tête "Authorization: Bearer <jeton>"
USERS: dict[str, dict] = {}                             # "base de données" : {email: {password_hash, role}}

app = FastAPI(title="Book&Ride - Unit 07 (version simple)")


class Credentials(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=10)                # on exige 10 caractères au moins


# --- Routes publiques -------------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/register", status_code=status.HTTP_201_CREATED)
def register(c: Credentials):
    email = c.email.lower()
    if email in USERS:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="E-mail already registered")
    USERS[email] = {
        "password_hash": password_hash.hash(c.password),            # 1. on stocke le HASH, jamais le mot de passe
        "role": "admin" if email in ADMIN_EMAILS else "user",       # le serveur décide du rôle, pas le client
    }
    return {"email": email, "role": USERS[email]["role"]}           # on ne renvoie JAMAIS le hash


@app.post("/login")
def login(c: Credentials):
    email = c.email.lower()
    user = USERS.get(email)
    # Même message si l'e-mail est inconnu ou si le mot de passe est faux : on ne dit pas quels comptes existent.
    if user is None or not password_hash.verify(c.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid e-mail or password")
    now = datetime.now(timezone.utc)
    claims = {"sub": email,                                         # sub = à qui appartient le jeton
              "role": user["role"],
              "iat": now,                                           # iat = émis à
              "exp": now + timedelta(minutes=JWT_EXPIRE_MIN)}       # exp = expire à (vérifié par PyJWT)
    # 2. Le jeton est SIGNÉ avec JWT_SECRET : lisible par tous, modifiable par personne.
    return {"access_token": jwt.encode(claims, JWT_SECRET, algorithm="HS256"), "token_type": "bearer"}


# --- Les deux contrôles (dépendances) ---------------------------------------------------------------
def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    """401 : on ne sait pas QUI appelle (pas de jeton, jeton falsifié, expiré, compte inconnu)."""
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        # algorithms=[...] est obligatoire : on ne fait jamais confiance à l'"alg" écrit dans le jeton.
        claims = jwt.decode(creds.credentials, JWT_SECRET, algorithms=["HS256"])
        email = claims["sub"]
    except (jwt.InvalidTokenError, KeyError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    if email not in USERS:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return {"email": email, "role": USERS[email]["role"]}           # le rôle vient du serveur, pas du jeton


def admin_only(user: dict = Depends(current_user)) -> dict:
    """403 : on sait QUI appelle, mais il n'a pas le droit."""
    if user["role"] != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user


# --- Routes protégées -------------------------------------------------------------------------------
@app.get("/me")
def me(user: dict = Depends(current_user)):                         # 3. connecté (401 sinon)
    return user


@app.get("/admin")
def admin_area(user: dict = Depends(admin_only)):                   # 3. admin (401 sinon, 403 si user)
    return {"message": f"Bienvenue dans la zone admin, {user['email']}"}
