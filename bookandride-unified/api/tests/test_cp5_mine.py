"""Checkpoint 5 - YOUR tests.   pytest -q tests/test_cp5_mine.py

Use the fixtures of conftest.py: client, alice, bob, admin (headers with a valid token).
"""

BOOK = {"title": "Dune", "author": "Frank Herbert", "stock": 2}


def test_user_cannot_update_or_delete_books(client, alice, admin):
    # the admin creates a book
    created = client.post("/books", json=BOOK, headers=admin)
    assert created.status_code == 201
    book_id = created.json()["id"]

    # alice is known (token) but not allowed -> 403 on PUT and DELETE
    assert client.put(f"/books/{book_id}", json={"stock": 99}, headers=alice).status_code == 403
    assert client.delete(f"/books/{book_id}", headers=alice).status_code == 403
    # nobody is identified (no token) -> 401, not 403
    assert client.delete(f"/books/{book_id}").status_code == 401

    # the book is untouched: the refused requests changed nothing
    assert client.get(f"/books/{book_id}").json()["stock"] == 2


def test_admin_sees_all_rentals(client, alice, bob, admin):
    # alice and bob rent one (different) bike each
    assert client.post("/rentals/start", json={"bike_id": "BIKE-01"}, headers=alice).status_code == 201
    assert client.post("/rentals/start", json={"bike_id": "BIKE-02"}, headers=bob).status_code == 201

    assert len(client.get("/rentals", headers=alice).json()) == 1      # only her own
    assert len(client.get("/rentals", headers=bob).json()) == 1        # only his own
    all_rentals = client.get("/rentals", headers=admin).json()         # the admin sees everything
    assert len(all_rentals) == 2
    assert {r["user_id"] for r in all_rentals} == {1, 2}


def test_login_email_is_case_insensitive(client, alice):
    # alice registered as alice@example.com; the same address written differently must work
    r = client.post("/auth/login", json={"email": "Alice@Example.COM", "password": "Correct-Horse-42"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
