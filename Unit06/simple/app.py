"""Unit 06 - version SIMPLE : un livre, trois formats, en un seul fichier (~70 lignes).

Idée à comprendre :   octets reçus --(Content-Type)--> dict --(Pydantic)--> livre valide --(Accept)--> octets envoyés
  * Content-Type = le format du corps que J'ENVOIE      * Accept = le format que JE VEUX en réponse
Plus loin (../enonce) : q-values, /convert, champ isbn, 406 avant toute écriture, 20 tests.
"""
import json

import xmltodict
import yaml
from defusedxml import ElementTree as SafeET
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError

app = FastAPI(title="Book&Ride - formats (simple)")
BOOKS: dict[int, dict] = {}                       # stockage en mémoire : pas de base de données


class BookIn(BaseModel):
    model_config = ConfigDict(extra="forbid")     # champ inconnu -> 422
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=120)
    price: float = Field(ge=0)


def kind(header: str | None) -> str:
    """'application/json; charset=utf-8' -> 'json'   (xml, yaml ou 415)"""
    mt = (header or "").split(";")[0].strip().lower()
    names = {"application/json": "json", "application/xml": "xml", "text/xml": "xml",
             "application/yaml": "yaml", "application/x-yaml": "yaml"}
    if mt not in names:
        raise HTTPException(415, f"Unsupported Content-Type '{mt}'")
    return names[mt]


def read(raw: bytes, k: str) -> dict:
    """octets -> dict, avec le parseur du Content-Type. Jamais pickle, jamais yaml.load."""
    try:
        if k == "json":
            return json.loads(raw)
        if k == "yaml":
            return yaml.safe_load(raw)
        SafeET.fromstring(raw, forbid_dtd=True)   # garde : ni DTD ni entités (billion laughs, XXE)
        return xmltodict.parse(raw)["book"]
    except Exception as e:
        raise HTTPException(400, f"Body is not valid {k}: {e}")


def wanted(accept: str | None) -> str:
    """Accept -> json | xml | yaml (le premier format connu de l'en-tête, JSON par défaut, 406 sinon)."""
    for part in (accept or "*/*").split(","):
        mt = part.split(";")[0].strip().lower()
        if mt in ("*/*", "application/json"):
            return "json"
        if mt in ("application/xml", "text/xml"):
            return "xml"
        if mt in ("application/yaml", "application/x-yaml"):
            return "yaml"
    raise HTTPException(406, "Not Acceptable: use application/json, application/xml or application/yaml")


def write(data: dict, k: str, status: int = 200) -> Response:
    """dict -> octets dans le format demandé."""
    if k == "xml":
        return Response(xmltodict.unparse({"book": data}, pretty=True), status, media_type="application/xml")
    if k == "yaml":
        return Response(yaml.safe_dump(data, sort_keys=False), status, media_type="application/yaml")
    return Response(json.dumps(data), status, media_type="application/json")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/books", status_code=201)
async def create(request: Request):
    out = wanted(request.headers.get("accept"))                       # 1. on peut répondre ? (sinon 406 sans rien écrire)
    k = kind(request.headers.get("content-type"))                     # 2. quel parseur ? (415 si inconnu)
    data = read(await request.body(), k)                              # 3. octets -> dict (400 si cassé)
    try:                                                              # 4. dict -> livre valide (422 sinon)
        # JSON et YAML ont de vrais types -> strict ; XML n'a que du texte -> lax ("12.5" devient 12.5)
        book = BookIn.model_validate(data, strict=(k != "xml"))
    except ValidationError as e:
        raise HTTPException(422, e.errors(include_url=False, include_context=False))
    book_id = max(BOOKS, default=0) + 1
    BOOKS[book_id] = {"id": book_id, **book.model_dump()}             # 5. on stocke
    resp = write(BOOKS[book_id], out, 201)                            # 6. dict -> octets
    resp.headers["Location"] = f"/books/{book_id}"
    return resp


@app.get("/books/{book_id}")
def read_book(book_id: int, request: Request):
    out = wanted(request.headers.get("accept"))
    if book_id not in BOOKS:
        raise HTTPException(404, "Book not found")
    return write(BOOKS[book_id], out)
