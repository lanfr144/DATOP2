"""Unit 03 tests, updated for Unit 07 (the routes now need a token)."""


def test_books_crud(client, admin):
    r = client.post("/books", json={"title": "Dune", "author": "Frank Herbert", "stock": 5}, headers=admin)
    assert r.status_code == 201
    book_id = r.json()["id"]
    assert client.get("/books", params={"search": "herbert"}).json()[0]["title"] == "Dune"
    assert client.put(f"/books/{book_id}", json={"stock": 10}, headers=admin).json()["stock"] == 10
    assert client.delete(f"/books/{book_id}", headers=admin).status_code == 204
    assert client.get(f"/books/{book_id}").status_code == 404


def test_rental_flow(client, alice):
    r = client.post("/rentals/start", json={"bike_id": "BIKE-01"}, headers=alice)
    assert r.status_code == 201
    rid = r.json()["rental_id"]
    assert client.post("/rentals/start", json={"bike_id": "BIKE-01"}, headers=alice).status_code == 409
    stop = client.post("/rentals/stop", json={"rental_id": rid}, headers=alice).json()
    assert stop == {"rental_id": rid, "duration_min": 1, "price_eur": 0.25}
