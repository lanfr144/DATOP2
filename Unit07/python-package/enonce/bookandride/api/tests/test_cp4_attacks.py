"""Checkpoint 4 - attack your own API.   pytest -q tests/test_cp4_attacks.py"""
import base64
import json
from datetime import datetime, timedelta, timezone

import jwt

from bookandride_api.security import JWT_SECRET

BOOK = {"title": "Dune", "author": "Frank Herbert", "stock": 2}


def b64(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()


def test_tampered_payload_rejected(client, alice):
    header, payload, signature = alice["Authorization"].split()[1].split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=="))
    claims["role"] = "admin"                         # I promote myself...
    forged = f"{header}.{b64(claims)}.{signature}"   # ...but keep the old signature
    r = client.post("/books", json=BOOK, headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_alg_none_rejected(client, alice):
    token = f'{b64({"alg": "none", "typ": "JWT"})}.{b64({"sub": "1", "role": "admin"})}.'
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_wrong_secret_rejected(client, alice):
    token = jwt.encode({"sub": "1", "role": "admin"}, "guessed-secret-guessed-secret-32", algorithm="HS256")
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_expired_token_rejected(client, alice):
    past = datetime.now(timezone.utc) - timedelta(hours=1)
    token = jwt.encode({"sub": "1", "role": "user", "exp": past}, JWT_SECRET, algorithm="HS256")
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_deleted_user_token_rejected(client):
    token = jwt.encode({"sub": "42", "role": "admin"}, JWT_SECRET, algorithm="HS256")
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
