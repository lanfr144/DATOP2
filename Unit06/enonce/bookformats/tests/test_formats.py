import json
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from app.main import BOOKS, app

client = TestClient(app)
DUNE = {"title": "Dune", "author": "Frank Herbert", "price": 12.5, "stock": 3}
DUNE_XML = ("<book><title>Dune</title><author>Frank Herbert</author>"
            "<price>12.5</price><stock>3</stock></book>")
J = {"Content-Type": "application/json"}
X = {"Content-Type": "application/xml"}


@pytest.fixture(autouse=True)
def empty_store():
    BOOKS.clear()


def test_create_json_answer_json():
    r = client.post("/books", json=DUNE)
    assert r.status_code == 201
    assert r.headers["content-type"].startswith("application/json")
    assert r.headers["location"] == "/books/1"
    assert r.json() == {**DUNE, "id": 1}


def test_create_xml_answer_xml():
    r = client.post("/books", content=DUNE_XML, headers={**X, "Accept": "application/xml"})
    assert r.status_code == 201
    assert r.headers["content-type"].startswith("application/xml")
    assert "<price>12.5</price>" in r.text


def test_same_book_three_formats():
    client.post("/books", json=DUNE)
    as_json = client.get("/books/1", headers={"Accept": "application/json"}).json()
    as_yaml = yaml.safe_load(client.get("/books/1", headers={"Accept": "application/yaml"}).text)
    xml = client.get("/books/1", headers={"Accept": "application/xml"}).text
    assert as_json == as_yaml
    assert "<title>Dune</title>" in xml


def test_accept_star_defaults_to_json():
    client.post("/books", json=DUNE)
    r = client.get("/books/1", headers={"Accept": "*/*"})
    assert r.headers["content-type"].startswith("application/json")


def test_accept_with_q_values():
    client.post("/books", json=DUNE)
    r = client.get("/books/1", headers={"Accept": "application/json;q=0.5, application/xml"})
    assert r.headers["content-type"].startswith("application/xml")


def test_unsupported_content_type_415():
    r = client.post("/books", content="title=Dune", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


def test_unsupported_accept_406():
    r = client.post("/books", json=DUNE, headers={"Accept": "application/pdf"})
    assert r.status_code == 406
    assert BOOKS == {}                      # nothing was written


def test_broken_json_400():
    r = client.post("/books", content=b'{"title": "Dune",', headers=J)
    assert r.status_code == 400


@pytest.mark.parametrize("change, field", [
    ({"price": "12.5"}, "price"),           # string instead of number (strict JSON)
    ({"price": -1}, "price"),
    ({"genre": "SF"}, "genre"),             # extra field forbidden
])
def test_validation_422_with_location(change, field):
    r = client.post("/books", json={**DUNE, **change})
    assert r.status_code == 422
    assert field in r.json()["detail"][0]["loc"]


def test_missing_author_422():
    r = client.post("/books", json={k: v for k, v in DUNE.items() if k != "author"})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["author"]


def test_billion_laughs_rejected():
    bomb = ('<?xml version="1.0"?><!DOCTYPE b [<!ENTITY a "aaaaaaaaaa">'
            '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]><book><title>&b;</title></book>')
    r = client.post("/books", content=bomb, headers=X)
    assert r.status_code == 400


def test_convert_json_to_xml_and_yaml():
    r = client.post("/convert?to=xml", json={"book": DUNE})
    assert r.headers["content-type"].startswith("application/xml") and "<book>" in r.text
    r = client.post("/convert?to=yaml", content=DUNE_XML, headers=X)
    assert yaml.safe_load(r.text)["book"]["title"] == "Dune"


def test_list_as_xml():
    client.post("/books", json=DUNE)
    client.post("/books", json={**DUNE, "title": "Neuromancer"})
    xml = client.get("/books", headers={"Accept": "application/xml"}).text
    assert xml.count("<book>") == 2 and "<books>" in xml


def test_schema_file_matches_payload():
    schema = json.loads(Path("schemas/book.schema.json").read_text())
    jsonschema.validate(DUNE, schema)                       # valid book passes
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**DUNE, "price": "free"}, schema)


# ---------------------------------------------------------------- Checkpoint 6: four new tests
def test_create_from_yaml():
    body = "title: Dune\nauthor: Frank Herbert\nprice: 12.5\n"          # no stock: the default applies
    r = client.post("/books", content=body, headers={"Content-Type": "application/yaml"})
    assert r.status_code == 201
    assert r.json()["stock"] == 0


def test_text_xml_alias_is_accepted():
    client.post("/books", json=DUNE)
    r = client.get("/books/1", headers={"Accept": "text/xml"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/xml")
    assert "<title>Dune</title>" in r.text


def test_convert_unknown_target_400():
    r = client.post("/convert?to=csv", json={"a": 1})
    assert r.status_code == 400


def test_isbn_rule():
    ok = client.post("/books", json={**DUNE, "isbn": "9780441172719"})
    assert ok.status_code == 201 and ok.json()["isbn"] == "9780441172719"
    bad = client.post("/books", json={**DUNE, "isbn": "12345"})
    assert bad.status_code == 422
    assert bad.json()["detail"][0]["loc"] == ["isbn"]
