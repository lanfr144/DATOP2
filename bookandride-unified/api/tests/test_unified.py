"""Ce que l'unification ajoute au paquet de l'Unit 07 : photos, import/export, vélos, /rentals/me, vue base, métriques."""
import json
from pathlib import Path

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32            # un début de PNG suffit (on vérifie les « magic bytes »)
BOOKS = {"title": "Dune", "author": "Frank Herbert", "stock": 3}


def make_book(client, admin, **extra):
    r = client.post("/books", json=BOOKS | extra, headers=admin)
    assert r.status_code == 201
    return r


# ---------- photos des livres (ADR-003) : écrire = admin ----------
def test_book_photo_upload_is_admin_only(client, admin, alice):
    book_id = make_book(client, admin).json()["id"]
    files = {"photo": ("cover.png", PNG, "image/png")}
    assert client.put(f"/books/{book_id}/photo", files=files).status_code == 401
    assert client.put(f"/books/{book_id}/photo", files=files, headers=alice).status_code == 403
    r = client.put(f"/books/{book_id}/photo", files=files, headers=admin)
    assert r.status_code == 200
    url = r.json()["photo_url"]
    assert url.startswith("/photos/books/book-") and url.endswith(".png")
    from bookandride_api.photos import PHOTOS_DIR
    assert (PHOTOS_DIR / url[len("/photos/"):]).is_file()           # le fichier existe sur le « serveur de fichiers »


def test_book_photo_replace_and_delete_remove_the_file(client, admin):
    from bookandride_api.photos import PHOTOS_DIR
    book_id = make_book(client, admin).json()["id"]
    first = client.put(f"/books/{book_id}/photo", files={"photo": ("a.png", PNG, "image/png")}, headers=admin).json()["photo_url"]
    second = client.put(f"/books/{book_id}/photo", files={"photo": ("b.png", PNG, "image/png")}, headers=admin).json()["photo_url"]
    assert first != second                                           # nouvelle photo = nouvelle URL (cache)
    assert not (PHOTOS_DIR / first[len("/photos/"):]).exists()      # l'ancien fichier a été supprimé
    assert client.delete(f"/books/{book_id}/photo", headers=admin).status_code == 204
    assert not (PHOTOS_DIR / second[len("/photos/"):]).exists()
    assert client.get(f"/books/{book_id}").json()["photo_url"] is None


def test_photo_must_be_a_real_image(client, admin):
    book_id = make_book(client, admin).json()["id"]
    bad_type = client.put(f"/books/{book_id}/photo", files={"photo": ("x.txt", b"hello", "text/plain")}, headers=admin)
    assert bad_type.status_code == 415
    fake = client.put(f"/books/{book_id}/photo", files={"photo": ("x.png", b"<script>alert(1)</script>", "image/png")}, headers=admin)
    assert fake.status_code == 415                                   # Content-Type menteur : le contenu est vérifié
    assert client.put("/books/999/photo", files={"photo": ("a.png", PNG, "image/png")}, headers=admin).status_code == 404


def test_create_book_sets_location_header(client, admin):
    r = make_book(client, admin)
    assert r.headers["Location"] == f"/books/{r.json()['id']}"
    assert client.post("/books", json=BOOKS | {"photo_url": "javascript:alert(1)"}, headers=admin).status_code == 422


# ---------- vélos ----------
def test_bike_photo_registers_the_bike(client, admin, alice):
    files = {"photo": ("b.png", PNG, "image/png")}
    assert client.put("/rentals/bikes/BIKE-07/photo", files=files, headers=alice).status_code == 403
    r = client.put("/rentals/bikes/BIKE-07/photo", files=files, headers=admin)
    assert r.status_code == 200 and r.json()["rented"] is False
    assert client.get("/rentals/bikes").json()[0]["bike_id"] == "BIKE-07"          # lecture publique
    client.post("/rentals/start", json={"bike_id": "BIKE-07"}, headers=alice)
    assert client.get("/rentals/bikes/BIKE-07").json()["rented"] is True
    assert client.get("/rentals/bikes/BIKE-99").status_code == 404
    assert client.get("/rentals/bikes/bad").status_code == 422
    assert client.delete("/rentals/bikes/BIKE-07/photo", headers=admin).status_code == 204


# ---------- import / export des livres ----------
def test_export_json_and_xml_are_public(client, admin):
    make_book(client, admin)
    j = client.get("/books/export", params={"format": "json"})
    assert j.status_code == 200 and "attachment" in j.headers["content-disposition"]
    assert json.loads(j.content)["books"][0]["title"] == "Dune"
    x = client.get("/books/export", params={"format": "xml", "search": "herbert"})
    assert x.status_code == 200 and b"<book " in x.content
    assert client.get("/books/export", params={"format": "csv"}).status_code == 422


def test_import_is_admin_only_and_merges(client, admin, alice):
    payload = json.dumps({"books": [{"title": "Dune", "author": "Frank Herbert", "stock": 9},
                                    {"title": "Emma", "author": "Jane Austen", "stock": 2},
                                    {"title": "", "author": "x", "stock": 1}]}).encode()
    files = {"file": ("books.json", payload, "application/json")}
    assert client.post("/books/import", files=files).status_code == 401
    assert client.post("/books/import", files=files, headers=alice).status_code == 403
    make_book(client, admin)
    report = client.post("/books/import", files=files, headers=admin).json()
    assert (report["created"], report["updated"], len(report["errors"])) == (1, 1, 1)
    assert [b["stock"] for b in client.get("/books", params={"search": "dune"}).json()] == [9]
    # mode replace sans confirm=true : refusé
    assert client.post("/books/import", files=files, params={"mode": "replace"}, headers=admin).status_code == 400


def test_import_xml_blocks_entities(client, admin):
    evil = b'<?xml version="1.0"?><!DOCTYPE books [<!ENTITY a "boom">]><books><book><title>&a;</title><author>x</author></book></books>'
    r = client.post("/books/import", files={"file": ("b.xml", evil, "application/xml")}, headers=admin)
    assert r.status_code == 400                                       # defusedxml refuse les entités (XXE, « billion laughs »)


# ---------- locations : /rentals/me, export, accès aux locations des autres ----------
def test_rentals_me_export_and_ownership(client, alice, bob, admin):
    start = client.post("/rentals/start", json={"bike_id": "BIKE-01"}, headers=alice)
    rid = start.json()["rental_id"]
    assert start.headers["Location"] == f"/rentals/{rid}"
    client.post("/rentals/start", json={"bike_id": "BIKE-02"}, headers=bob)
    mine = client.get("/rentals/me", headers=alice).json()
    assert [r["bike_id"] for r in mine] == ["BIKE-01"]
    assert len(client.get("/rentals", headers=admin).json()) == 2        # l'admin voit tout...
    assert client.get("/rentals/me", headers=admin).json() == []         # ...mais /me reste « mes » locations
    assert client.get(f"/rentals/{rid}", headers=alice).status_code == 200
    assert client.get(f"/rentals/{rid}", headers=bob).status_code == 404     # pas de 403 : on ne confirme pas l'id
    assert client.get(f"/rentals/{rid}", headers=admin).status_code == 200
    assert client.get("/rentals/me").status_code == 401
    exp = client.get("/rentals/export", params={"format": "json"}, headers=alice)
    assert json.loads(exp.content)["count"] == 1
    xml = client.get("/rentals/export", params={"format": "xml", "status": "running"}, headers=alice)
    assert b"<rental " in xml.content
    assert json.loads(client.get("/rentals/export", params={"status": "finished"}, headers=alice).content)["count"] == 0


# ---------- vue de la base (admin) et métriques ----------
def test_admin_database_view_masks_password_hashes(client, admin, alice):
    assert client.get("/admin/database").status_code == 401
    assert client.get("/admin/database", headers=alice).status_code == 403
    r = client.get("/admin/database", params={"table": "users"}, headers=admin)
    assert r.status_code == 200
    rows = r.json()["tables"][0]["rows"]
    assert rows and all(row["password_hash"] == "[masked]" for row in rows)
    assert "argon2" not in r.text
    assert client.get("/admin/database", params={"table": "nope"}, headers=admin).status_code == 404


def test_metrics_use_route_templates(client, alice):
    rid = client.post("/rentals/start", json={"bike_id": "BIKE-05"}, headers=alice).json()["rental_id"]
    client.get(f"/rentals/{rid}", headers=alice)
    text = client.get("/metrics").text
    assert 'path="/rentals/{rental_id}"' in text                      # le modèle, pas /rentals/1 (cardinalité)
    assert "rentals_started_total" in text
