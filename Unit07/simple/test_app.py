"""Tests de la version simple.   pytest -q"""
import os

# Doit être défini AVANT d'importer l'application (le secret est lu à l'import).
os.environ["JWT_SECRET"] = "secret-de-test-uniquement-pour-pytest-32+"
os.environ["ADMIN_EMAILS"] = "admin@bookandride.lu"

import jwt
import pytest
from fastapi.testclient import TestClient

from app import JWT_SECRET, USERS, app, password_hash

PWD = "Correct-Horse-42"


@pytest.fixture()
def client():
    USERS.clear()                                   # base vide pour chaque test
    return TestClient(app)


def login_header(client, email):
    client.post("/register", json={"email": email, "password": PWD})
    token = client.post("/login", json={"email": email, "password": PWD}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_hash_is_salted_and_verifiable():
    h1, h2 = password_hash.hash(PWD), password_hash.hash(PWD)
    assert h1 != h2 and h1.startswith("$argon2id$")             # sel aléatoire -> hashes différents
    assert password_hash.verify(PWD, h1) and not password_hash.verify("autre-mot-de-passe", h1)


def test_register_never_returns_the_hash(client):
    r = client.post("/register", json={"email": "alice@example.com", "password": PWD})
    assert r.status_code == 201 and r.json() == {"email": "alice@example.com", "role": "user"}


def test_login_wrong_password_and_unknown_user_look_the_same(client):
    client.post("/register", json={"email": "alice@example.com", "password": PWD})
    a = client.post("/login", json={"email": "alice@example.com", "password": "mauvais-mot-de-passe"})
    b = client.post("/login", json={"email": "ghost@example.com", "password": PWD})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_me_needs_a_token(client):
    assert client.get("/me").status_code == 401                                   # personne
    assert client.get("/me", headers=login_header(client, "alice@example.com")).status_code == 200


def test_admin_route_401_403_200(client):
    assert client.get("/admin").status_code == 401                                # pas de jeton
    assert client.get("/admin", headers=login_header(client, "alice@example.com")).status_code == 403
    assert client.get("/admin", headers=login_header(client, "admin@bookandride.lu")).status_code == 200


def test_tampered_token_is_rejected(client):
    token = login_header(client, "alice@example.com")["Authorization"].split()[1]
    forged = jwt.encode({"sub": "alice@example.com", "role": "admin"}, "un-autre-secret-de-32-caracteres!!", algorithm="HS256")
    assert client.get("/admin", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    assert client.get("/me", headers={"Authorization": f"Bearer {token}x"}).status_code == 401   # signature cassée


def test_expired_token_is_rejected(client):
    login_header(client, "alice@example.com")
    old = jwt.encode({"sub": "alice@example.com", "role": "user", "exp": 1}, JWT_SECRET, algorithm="HS256")
    assert client.get("/me", headers={"Authorization": f"Bearer {old}"}).status_code == 401
