import pytest
import yaml
from fastapi.testclient import TestClient

from app import BOOKS, app

client = TestClient(app)
DUNE = {"title": "Dune", "author": "Frank Herbert", "price": 12.5}
XML = "<book><title>Dune</title><author>Frank Herbert</author><price>12.5</price></book>"


@pytest.fixture(autouse=True)
def empty():
    BOOKS.clear()


def test_json_in_json_out():
    r = client.post("/books", json=DUNE)
    assert r.status_code == 201 and r.json() == {"id": 1, **DUNE} and r.headers["location"] == "/books/1"


def test_same_book_three_formats():
    client.post("/books", json=DUNE)
    assert client.get("/books/1", headers={"Accept": "application/json"}).json()["title"] == "Dune"
    assert yaml.safe_load(client.get("/books/1", headers={"Accept": "application/yaml"}).text)["price"] == 12.5
    assert "<title>Dune</title>" in client.get("/books/1", headers={"Accept": "application/xml"}).text


def test_xml_is_lax_json_is_strict():
    assert client.post("/books", content=XML, headers={"Content-Type": "application/xml"}).status_code == 201   # "12.5" -> 12.5
    assert client.post("/books", json={**DUNE, "price": "12.5"}).status_code == 422                            # chaîne refusée


@pytest.mark.parametrize("ctype,accept,expected", [("text/plain", "*/*", 415), ("application/json", "application/pdf", 406)])
def test_415_and_406(ctype, accept, expected):
    r = client.post("/books", content="x", headers={"Content-Type": ctype, "Accept": accept})
    assert r.status_code == expected and BOOKS == {}


def test_broken_json_400():
    assert client.post("/books", content=b'{"title": "Dune",', headers={"Content-Type": "application/json"}).status_code == 400


def test_billion_laughs_rejected():
    bomb = ('<?xml version="1.0"?><!DOCTYPE b [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;">]>'
            "<book><title>&b;</title><author>x</author><price>1</price></book>")
    r = client.post("/books", content=bomb, headers={"Content-Type": "application/xml"})
    assert r.status_code == 400
