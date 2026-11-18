import json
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


def test_export_and_import_with_filters():
    with TestClient(app) as client:
        for title, author, stock in [("Export One", "Ann Writer", 3), ("Export Two", "Bob Author", 0)]:
            client.post("/books", json={"title": title, "author": author, "stock": stock})
        r = client.get("/books/export", params={"format": "json", "search": "export", "min_stock": 1})
        assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
        doc = r.json()
        assert [b["title"] for b in doc["books"]] == ["Export One"] and doc["filters"]["min_stock"] == 1
        xml = client.get("/books/export", params={"format": "xml", "author": "bob"})
        assert xml.headers["content-type"].startswith("application/xml") and b"<title>Export Two</title>" in xml.content

        # import: merge updates "Export One" (same title + author), creates "New Book",
        # skips the book outside the restriction and reports the invalid one
        data = {"books": [{"title": "Export One", "author": "Ann Writer", "stock": 9},
                          {"title": "New Book", "author": "Ann Writer", "stock": 1},
                          {"title": "Other", "author": "Zed", "stock": 1},
                          {"title": "", "author": "Ann Writer"}]}
        r = client.post("/books/import", params={"search": "ann"},
                        files={"file": ("books.json", json.dumps(data), "application/json")})
        report = r.json()
        assert r.status_code == 200, report
        assert (report["updated"], report["created"], report["skipped"], len(report["errors"])) == (1, 1, 1, 1)
        assert client.get("/books", params={"search": "export one"}).json()[0]["stock"] == 9

        xml_file = b"<books><book><title>Xml Book</title><author>Ann Writer</author><stock>2</stock></book></books>"
        r = client.post("/books/import", files={"file": ("b.xml", xml_file, "application/xml")})
        assert r.json()["created"] == 1
        assert client.post("/books/import", files={"file": ("b.json", b"{oops", "application/json")}).status_code == 400
        # replace needs an explicit confirmation, then only touches the books inside the filter
        assert client.post("/books/import", params={"mode": "replace"},
                           files={"file": ("b.xml", xml_file, "application/xml")}).status_code == 400
        r = client.post("/books/import", params={"mode": "replace", "confirm": "true", "search": "xml book"},
                        files={"file": ("b.xml", xml_file, "application/xml")})
        assert (r.json()["deleted"], r.json()["created"]) == (1, 1)
        assert client.get("/books", params={"search": "bob author"}).json()          # untouched


def test_database_view():
    with TestClient(app) as client:
        client.post("/books", json={"title": "Db Book", "author": "Viewer"})
        info = client.get("/books/database", params={"limit": 1}).json()
        books = next(t for t in info["tables"] if t["name"] == "books")
        assert books["count"] >= 1 and len(books["rows"]) == 1
        assert {"id", "title", "photo_url"} <= {c["name"] for c in books["columns"]}
        assert next(c for c in books["columns"] if c["name"] == "id")["primary_key"] is True
        assert client.get("/books/database", params={"table": "nope"}).status_code == 404
