"""Unit 04bis - version SIMPLE : les 10 situations de l'exercice 1, jouées pour de vrai.

Une toute petite API (3 routes) produit les codes que SERT l'application (200, 201, 422, 401, 409, 403, 405).
Les trois autres (502, 429, 504) ne viennent PAS de l'application mais de la PASSERELLE : on les simule avec
une fonction de quelques lignes, car c'est la passerelle qui décide.

Lancer :  python codes_demo.py        (ou : bash scripts/run_in_docker.sh)
"""
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()
BOOKS = {7: {"id": 7, "title": "Dune", "year": 1965}}
RENTED_BIKES = {"BIKE-01"}


class BookIn(BaseModel):
    title: str = Field(min_length=1)
    year: int                                   # "abc" n'est pas un entier -> 422 (FastAPI le fait tout seul)


@app.get("/books/{book_id}")
def read_book(book_id: int):
    if book_id not in BOOKS:
        raise HTTPException(404, "Book not found")
    return BOOKS[book_id]                       # 200 par défaut


@app.post("/books", status_code=201)            # 201 Created : une nouvelle ressource existe
def create_book(book: BookIn):
    return {"id": 8, **book.model_dump()}


@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int, x_role: str = Header("student")):
    if x_role != "admin":
        raise HTTPException(403, "Forbidden")   # 403 : je sais qui tu es, mais non
    return None


@app.post("/rentals/start", status_code=201)
def start_rental(bike_id: str, x_api_key: str | None = Header(None)):
    if x_api_key != "demo-key":
        raise HTTPException(401, "Missing or invalid API key")      # 401 : qui es-tu ?
    if bike_id in RENTED_BIKES:
        raise HTTPException(409, "Bike already rented")             # 409 : valide, mais en conflit avec l'état
    return {"bike_id": bike_id}


@app.get("/health")
def health():
    return {"status": "ok"}                     # DELETE /health -> 405 : la route existe, pas avec cette méthode


def gateway(upstream_up: bool, upstream_seconds: float, requests_last_second: int) -> int:
    """Ce que NGINX (Unit 04) répond avant même que le service soit appelé."""
    if requests_last_second > 10:               # limit_req : 10 requêtes/s par IP
        return 429
    if not upstream_up:
        return 502                              # Bad Gateway : pas de réponse (ou réponse cassée) du service
    if upstream_seconds > 60:
        return 504                              # Gateway Timeout : le service répond trop lentement
    return 200


client = TestClient(app)

# (numéro, situation, fonction qui la joue)
SITUATIONS = [
    (1, "GET /books/7, le livre existe", lambda: client.get("/books/7").status_code),
    (2, "POST /books avec des données valides", lambda: client.post("/books", json={"title": "Emma", "year": 1815}).status_code),
    (3, 'POST /books avec "year": "abc"', lambda: client.post("/books", json={"title": "Emma", "year": "abc"}).status_code),
    (4, "POST /rentals/start sans X-API-Key", lambda: client.post("/rentals/start?bike_id=BIKE-02").status_code),
    (5, "POST /rentals/start, vélo déjà loué", lambda: client.post("/rentals/start?bike_id=BIKE-01", headers={"X-API-Key": "demo-key"}).status_code),
    (6, "Clé valide, mais un élève fait DELETE /books/7", lambda: client.delete("/books/7", headers={"X-Role": "student"}).status_code),
    (7, "DELETE /health", lambda: client.delete("/health").status_code),
    (8, "Conteneur rentals arrêté, appel via la passerelle", lambda: gateway(False, 0, 1)),
    (9, "40 requêtes en une seconde via la passerelle", lambda: gateway(True, 0.01, 40)),
    (10, "Le service books met 90 s à répondre via NGINX", lambda: gateway(True, 90, 1)),
]

if __name__ == "__main__":
    print("n°  code  qui répond      situation")
    for n, text, play in SITUATIONS:
        code = play()
        who = "la passerelle" if n >= 8 else "l'application"
        print(f"{n:>2}   {code}   {who:<14}  {text}")
    print("\nRègle : le 1er chiffre dit QUI doit agir (4xx = le client, 5xx = le serveur) ; "
          "502/504 viennent de la passerelle : va voir le service DERRIÈRE elle.")
