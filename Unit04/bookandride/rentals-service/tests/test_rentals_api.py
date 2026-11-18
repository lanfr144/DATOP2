import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"   # set BEFORE importing the app
os.environ["PHOTOS_DIR"] = "./test-photos"

from pathlib import Path  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.drop_all(bind=engine)
USER = {"X-User-Id": "1"}          # in production this header is added by the gateway


def test_rental_flow():
    with TestClient(app) as client:
        r = client.post("/rentals/start", json={"bike_id": "BIKE-01"}, headers=USER)
        assert r.status_code == 201
        rid = r.json()["rental_id"]
        assert r.headers["location"] == f"/rentals/{rid}"
        assert client.get(r.headers["location"], headers=USER).status_code == 200
        assert client.get(r.headers["location"], headers={"X-User-Id": "2"}).status_code == 404
        other = client.post("/rentals/stop", json={"rental_id": rid}, headers={"X-User-Id": "2"})
        assert other.status_code == 404                     # not your rental
        stop = client.post("/rentals/stop", json={"rental_id": rid}, headers=USER)
        assert stop.json()["price_eur"] == 0.25


def test_user_header_required():
    with TestClient(app) as client:
        r = client.post("/rentals/start", json={"bike_id": "BIKE-02"})
        assert r.status_code == 422                         # X-User-Id missing


def test_metrics_exposed():
    with TestClient(app) as client:
        body = client.get("/metrics").text
        assert "rentals_started_total" in body and "http_requests_total" in body


JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32          # starts like a real JPEG file


def test_bike_photo():
    with TestClient(app) as client:
        assert client.get("/rentals/bikes/BIKE-05").status_code == 404
        r = client.put("/rentals/bikes/BIKE-05/photo", files={"photo": ("b.jpg", JPEG, "image/jpeg")})
        assert r.status_code == 200
        bike = r.json()
        assert bike["bike_id"] == "BIKE-05" and bike["rented"] is False
        assert bike["photo_url"].startswith("/photos/bikes/bike-05-")
        assert (Path("test-photos") / bike["photo_url"].removeprefix("/photos/")).exists()
        client.post("/rentals/start", json={"bike_id": "BIKE-05"}, headers=USER)
        assert client.get("/rentals/bikes/BIKE-05").json()["rented"] is True
        assert any(b["bike_id"] == "BIKE-05" for b in client.get("/rentals/bikes").json())
        assert client.delete("/rentals/bikes/BIKE-05/photo").status_code == 204
        assert client.get("/rentals/bikes/BIKE-05").json()["photo_url"] is None
        assert client.put("/rentals/bikes/CAR-1/photo",
                          files={"photo": ("b.jpg", JPEG, "image/jpeg")}).status_code == 422


def test_export_my_rentals():
    with TestClient(app) as client:
        rid = client.post("/rentals/start", json={"bike_id": "BIKE-09"}, headers=USER).json()["rental_id"]
        client.post("/rentals/start", json={"bike_id": "BIKE-10"}, headers={"X-User-Id": "2"})
        doc = client.get("/rentals/export", params={"bike_id": "bike-09"}, headers=USER).json()
        assert [r["rental_id"] for r in doc["rentals"]] == [rid] and doc["user_id"] == 1   # only MY rentals
        running = client.get("/rentals/export", params={"status": "running"}, headers=USER).json()
        assert all(r["stopped_at"] is None for r in running["rentals"])
        xml = client.get("/rentals/export", params={"format": "xml"}, headers=USER)
        assert xml.headers["content-type"].startswith("application/xml") and b"<bike_id>BIKE-09</bike_id>" in xml.content


def test_database_view():
    with TestClient(app) as client:
        info = client.get("/rentals/database").json()
        assert {"rentals", "bikes"} <= {t["name"] for t in info["tables"]}
        one = client.get("/rentals/database", params={"table": "bikes"}).json()["tables"]
        assert [t["name"] for t in one] == ["bikes"]
