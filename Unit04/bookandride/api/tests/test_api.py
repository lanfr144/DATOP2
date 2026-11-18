import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"   # must be set BEFORE importing the app
os.environ["PHOTOS_DIR"] = "./test-photos"          # photos written here during the tests

from pathlib import Path  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.drop_all(bind=engine)


def test_books_crud():
    with TestClient(app) as client:
        r = client.post("/books", json={"title": "Dune", "author": "Frank Herbert", "stock": 5})
        assert r.status_code == 201
        book_id = r.json()["id"]
        assert r.headers["location"] == f"/books/{book_id}"
        assert client.get("/books", params={"search": "herbert"}).json()[0]["title"] == "Dune"
        assert client.put(f"/books/{book_id}", json={"stock": 10}).json()["stock"] == 10
        assert client.delete(f"/books/{book_id}").status_code == 204
        assert client.get(f"/books/{book_id}").status_code == 404


def test_rentals_are_gone_from_books_service():
    with TestClient(app) as client:
        assert client.post("/rentals/start", json={"bike_id": "BIKE-01"}).status_code == 404


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32          # starts like a real PNG file


def test_book_photo_upload_replace_delete():
    with TestClient(app) as client:
        book_id = client.post("/books", json={"title": "Dune", "author": "Frank Herbert"}).json()["id"]
        r = client.put(f"/books/{book_id}/photo", files={"photo": ("dune.png", PNG, "image/png")})
        assert r.status_code == 200
        url = r.json()["photo_url"]
        assert url.startswith("/photos/books/book-") and url.endswith(".png")
        first = Path("test-photos") / url.removeprefix("/photos/")
        assert first.read_bytes() == PNG                       # the FILE is on the file server...
        assert client.get(f"/books/{book_id}").json()["photo_url"] == url   # ...the DB keeps its URL
        # replacing the photo gives a new URL and removes the old file
        url2 = client.put(f"/books/{book_id}/photo",
                          files={"photo": ("d.png", PNG, "image/png")}).json()["photo_url"]
        assert url2 != url and not first.exists()
        assert client.delete(f"/books/{book_id}/photo").status_code == 204
        assert client.get(f"/books/{book_id}").json()["photo_url"] is None
        assert not (Path("test-photos") / url2.removeprefix("/photos/")).exists()


def test_book_photo_validation():
    with TestClient(app) as client:
        book_id = client.post("/books", json={"title": "X", "author": "Y"}).json()["id"]
        bad_type = client.put(f"/books/{book_id}/photo", files={"photo": ("a.txt", b"hello", "text/plain")})
        assert bad_type.status_code == 415
        fake_png = client.put(f"/books/{book_id}/photo", files={"photo": ("a.png", b"hello", "image/png")})
        assert fake_png.status_code == 415                     # content checked, not only the type
        assert client.put("/books/999999/photo",
                          files={"photo": ("a.png", PNG, "image/png")}).status_code == 404


def test_book_photo_as_external_url():
    with TestClient(app) as client:
        r = client.post("/books", json={"title": "Dune", "author": "Frank Herbert",
                                        "photo_url": "https://example.com/dune.jpg"})
        assert r.status_code == 201 and r.json()["photo_url"] == "https://example.com/dune.jpg"
        assert client.post("/books", json={"title": "X", "author": "Y",
                                           "photo_url": "file:///etc/passwd"}).status_code == 422
