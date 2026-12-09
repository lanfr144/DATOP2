"""Démo expliquée : le même livre en JSON, XML et YAML, puis les 3 erreurs de format et la garde XML.
Lancer : bash scripts/explain.sh   (Docker)   ou   python explain.py"""
from fastapi.testclient import TestClient

from app import app

c = TestClient(app)
book = {"title": "Dune", "author": "Frank Herbert", "price": 12.5}


def show(title):
    print(f"\n\033[1m=== {title} ===\033[0m")


show("1. Je POSTe du JSON ; je demande du JSON, puis du XML, puis du YAML (en-tête Accept)")
r = c.post("/books", json=book)
print("   POST /books ->", r.status_code, r.headers["content-type"], "| Location:", r.headers["location"])
for accept in ("application/json", "application/xml", "application/yaml"):
    r = c.get("/books/1", headers={"Accept": accept})
    print(f"\n   Accept: {accept}  ->  {r.status_code}  {r.headers['content-type']}")
    print("   " + r.text.strip().replace("\n", "\n   "))

show("2. Le Content-Type choisit le PARSEUR : ici j'envoie du XML")
xml = "<book><title>Emma</title><author>Jane Austen</author><price>9.9</price></book>"
r = c.post("/books", content=xml, headers={"Content-Type": "application/xml", "Accept": "application/json"})
print("   <price>9.9</price> (du TEXTE) est devenu", r.json()["price"], type(r.json()["price"]).__name__, "-> XML est validé en mode lax")
r = c.post("/books", json={**book, "price": "12.5"})
print("   JSON avec \"price\": \"12.5\" ->", r.status_code, r.json()["detail"][0]["type"], "-> JSON est validé en mode strict")

show("3. Les erreurs de format : qui dit quoi ?")
r = c.post("/books", content="a;b;1", headers={"Content-Type": "text/csv"})
print("   Content-Type: text/csv           ->", r.status_code, "(je ne sais pas LIRE ce format)")
r = c.post("/books", json=book, headers={"Accept": "application/pdf"})
print("   Accept: application/pdf          ->", r.status_code, "(je ne sais pas PRODUIRE ce format)")
r = c.post("/books", content=b'{"title": ', headers={"Content-Type": "application/json"})
print("   JSON cassé                       ->", r.status_code, "(corps illisible)")
r = c.post("/books", json={**book, "genre": "SF"})
print("   champ inconnu \"genre\"           ->", r.status_code, r.json()["detail"][0]["type"], "(corps lisible mais invalide)")

show("4. Sécurité : une entité XML qui en contient d'autres (billion laughs)")
bomb = ('<?xml version="1.0"?><!DOCTYPE b [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        "<book><title>&b;</title><author>x</author><price>1</price></book>")
r = c.post("/books", content=bomb, headers={"Content-Type": "application/xml"})
print("   ->", r.status_code, r.json()["detail"][:60], "...")
print("   Règles : jamais pickle.loads ni yaml.load sur des données étrangères ; XML sans DTD ni entités.")
