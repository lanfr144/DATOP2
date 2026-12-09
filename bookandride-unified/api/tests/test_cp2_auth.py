"""Checkpoint 2 - register and login.   pytest -q tests/test_cp2_auth.py"""
import jwt

from conftest import PASSWORD


def test_register_returns_201_without_hash(client):
    r = client.post("/auth/register", json={"email": "Alice@Example.com", "password": PASSWORD})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "email": "alice@example.com", "role": "user"}


def test_register_twice_409(client):
    body = {"email": "alice@example.com", "password": PASSWORD}
    client.post("/auth/register", json=body)
    assert client.post("/auth/register", json=body).status_code == 409


def test_weak_password_422(client):
    r = client.post("/auth/register", json={"email": "a@example.com", "password": "123"})
    assert r.status_code == 422


def test_login_gives_a_jwt(client):
    client.post("/auth/register", json={"email": "alice@example.com", "password": PASSWORD})
    r = client.post("/auth/login", json={"email": "alice@example.com", "password": PASSWORD})
    assert r.status_code == 200
    token = r.json()["access_token"]
    claims = jwt.decode(token, options={"verify_signature": False})   # readable by anyone!
    assert claims["sub"] == "1" and claims["role"] == "user" and "exp" in claims


def test_wrong_password_and_unknown_user_same_401(client):
    client.post("/auth/register", json={"email": "alice@example.com", "password": PASSWORD})
    a = client.post("/auth/login", json={"email": "alice@example.com", "password": "nope-nope-nope"})
    b = client.post("/auth/login", json={"email": "ghost@example.com", "password": PASSWORD})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()                      # no hint for attackers


def test_admin_email_gets_admin_role(client):
    r = client.post("/auth/register", json={"email": "admin@bookandride.lu", "password": PASSWORD})
    assert r.json()["role"] == "admin"
