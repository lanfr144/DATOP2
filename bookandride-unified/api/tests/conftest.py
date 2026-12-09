import os

# must be set BEFORE the package is imported
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["PHOTOS_DIR"] = tempfile.mkdtemp(prefix="bookandride-photos-")
os.environ["ADMIN_EMAILS"] = "admin@bookandride.lu"
os.environ["JWT_SECRET"] = "test-secret-only-for-pytest-32-characters"

import pytest
from fastapi.testclient import TestClient

from bookandride_api.db import Base, engine
from bookandride_api.main import app

PASSWORD = "Correct-Horse-42"


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)              # fresh database for every test
    with TestClient(app) as c:
        yield c


def register_and_login(client, email):
    client.post("/auth/register", json={"email": email, "password": PASSWORD})
    r = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def alice(client):
    return register_and_login(client, "alice@example.com")


@pytest.fixture()
def bob(client):
    return register_and_login(client, "bob@example.com")


@pytest.fixture()
def admin(client):
    return register_and_login(client, "admin@bookandride.lu")
