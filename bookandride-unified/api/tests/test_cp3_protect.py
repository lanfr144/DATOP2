"""Checkpoint 3 - protected routes, 401 vs 403, own data only.   pytest -q tests/test_cp3_protect.py"""
BOOK = {"title": "Dune", "author": "Frank Herbert", "stock": 2}


def test_me(client, alice):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers=alice).json()["email"] == "alice@example.com"


def test_books_read_is_public(client):
    assert client.get("/books").status_code == 200


def test_books_write_401_403_201(client, alice, admin):
    assert client.post("/books", json=BOOK).status_code == 401                 # who are you?
    assert client.post("/books", json=BOOK, headers=alice).status_code == 403  # not allowed
    assert client.post("/books", json=BOOK, headers=admin).status_code == 201


def test_rentals_need_a_token(client):
    assert client.post("/rentals/start", json={"bike_id": "BIKE-01"}).status_code == 401


def test_header_spoofing_no_longer_works(client, alice):
    r = client.post("/rentals/start", json={"bike_id": "BIKE-01"},
                    headers={**alice, "X-User-Id": "99"})
    assert r.status_code == 201
    mine = client.get("/rentals", headers=alice).json()
    assert mine[0]["user_id"] == 1                   # from the token, not from the header


def test_bob_cannot_stop_alice_rental(client, alice, bob):
    rid = client.post("/rentals/start", json={"bike_id": "BIKE-01"}, headers=alice).json()["rental_id"]
    assert client.post("/rentals/stop", json={"rental_id": rid}, headers=bob).status_code == 404
    assert client.get("/rentals", headers=bob).json() == []
    assert client.post("/rentals/stop", json={"rental_id": rid}, headers=alice).status_code == 200
