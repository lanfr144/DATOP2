"""Unit 07 - passwords, tokens and the dependencies that protect the routes."""
import os
from datetime import datetime, timedelta, timezone

import jwt                                           # PyJWT
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from .db import get_db
from .models import User

# The secret comes ONLY from the environment (.env, never committed). No default value:
# a secret written in the code would be in git, and anybody could forge admin tokens.
JWT_SECRET = os.getenv("JWT_SECRET", "")
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET missing or shorter than 32 characters: "
                       "run scripts/gen_env.sh (creates .env with random secrets)")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MIN = int(os.getenv("JWT_EXPIRE_MIN", "30"))

password_hash = PasswordHash.recommended()           # Argon2id, salt included
bearer = HTTPBearer(auto_error=False)                # reads "Authorization: Bearer <token>"


# ---------------------------------------------------------------- passwords (CP1)
def hash_password(plain: str) -> str:
    """CP1 - Argon2id hash of the password.

    pwdlib generates a RANDOM salt for every call and stores it inside the returned
    string ($argon2id$v=19$m=...,t=...,p=...$salt$hash): that is why two hashes of the
    same password differ, and why verify_password() needs nothing but the string.
    """
    return password_hash.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """CP1 - True if `plain` matches the stored hash (the salt is read from `hashed`)."""
    return password_hash.verify(plain, hashed)


# ---------------------------------------------------------------- tokens (CP2)
def create_access_token(user: User) -> str:
    """CP2 - build the claims and sign them with HS256.

    A JWT is SIGNED, not ENCRYPTED: anybody can read the claims, so only non-secret
    data goes in. Nobody without JWT_SECRET can change them (the signature would break).
    """
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user.id),                              # subject: who (a STRING per RFC 7519)
        "role": user.role,                                # used for the 403 decision
        "iat": now,                                       # issued at
        "exp": now + timedelta(minutes=JWT_EXPIRE_MIN),   # expiry: checked by PyJWT on decode
    }
    return jwt.encode(claims, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    # algorithms=[...] is mandatory: never trust the "alg" written in the token itself
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


# ---------------------------------------------------------------- dependencies (CP3)
UNAUTHORIZED = HTTPException(
    status.HTTP_401_UNAUTHORIZED, detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},          # RFC 6750: say which scheme we expect
)


def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                     db: Session = Depends(get_db)) -> User:
    """CP3 - AUTHENTICATION: who is calling?  401 if we cannot tell.

    401 when the token is missing, malformed, forged, unsigned, expired,
    or when the user it names no longer exists.
    """
    if creds is None:                                    # no "Authorization: Bearer ..." header
        raise UNAUTHORIZED
    try:
        claims = decode_access_token(creds.credentials)  # checks signature, alg and exp
        user = db.get(User, int(claims["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise UNAUTHORIZED                               # same answer whatever the reason
    if user is None:                                     # valid token, but the account was deleted
        raise UNAUTHORIZED
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """CP3 - AUTHORIZATION: may this (known) user do this?  403 if not.

    Order matters: get_current_user runs first (401), then this check (403).
    The starter hint says `is not "admin"`; `!=` is the right operator for strings
    (`is` compares object identity, not content).
    """
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user
