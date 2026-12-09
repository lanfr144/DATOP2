from fastapi import FastAPI, HTTPException, Request
from pydantic import ValidationError

from .formats import JSON, SUPPORTED, XML, YAML, media_type, negotiate, parse_body, render
from .models import BookIn

app = FastAPI(title="Book&Ride - formats lab", version="1.0.0")
BOOKS: dict[int, dict] = {}       # in-memory store: the database is not today's topic


def validate_book(data, content_type: str) -> BookIn:
    """dict -> BookIn, or 422 with the precise location of every error."""
    if not isinstance(data, dict):
        raise HTTPException(422, detail=[{"loc": ["body"], "msg": "One book expected"}])
    # JSON and YAML carry real types: be strict ("12.5" is NOT a number).
    # XML only has text: let Pydantic convert "12.5" -> 12.5 and "true" -> True.
    strict = media_type(content_type) != XML
    try:
        return BookIn.model_validate(data, strict=strict)
    except ValidationError as e:
        raise HTTPException(422, detail=e.errors(include_url=False, include_context=False))


@app.get("/health")
def health():
    return {"status": "ok", "formats": list(SUPPORTED)}


@app.post("/books", status_code=201)
async def create_book(request: Request):
    accept = negotiate(request.headers.get("accept"))  # first: no write if we cannot answer
    ctype = request.headers.get("content-type")
    data = parse_body(await request.body(), ctype)     # 1. bytes -> dict    (deserialize)
    book_in = validate_book(data, ctype)               # 2. dict -> model    (validate)
    book_id = max(BOOKS, default=0) + 1
    BOOKS[book_id] = {"id": book_id, **book_in.model_dump(exclude_none=True)}  # 3. store
    resp = render(BOOKS[book_id], accept, status_code=201)  # 4. dict -> bytes
    resp.headers["Location"] = f"/books/{book_id}"
    return resp


@app.get("/books")
def list_books(request: Request):
    return render(list(BOOKS.values()), negotiate(request.headers.get("accept")))


@app.get("/books/{book_id}")
def get_book(book_id: int, request: Request):
    accept = negotiate(request.headers.get("accept"))
    if book_id not in BOOKS:
        raise HTTPException(404, detail="Book not found")
    return render(BOOKS[book_id], accept)


@app.post("/convert")
async def convert(request: Request, to: str = "json"):
    """Checkpoint 4 - any supported format in, any format out. No validation (pure conversion).

    1. `to` ("json" | "xml" | "yaml") picks the target format; anything else -> 400.
    2. root="" keeps the root element of an XML body: {"book": {...}}.
    3. XML needs exactly ONE root element: unwrap a one-key dict, otherwise use "root".
    4. render() serializes in the target format.
    """
    targets = {"json": JSON, "xml": XML, "yaml": YAML}                    # TODO 1
    target = targets.get(to)
    if target is None:
        raise HTTPException(400, detail=f"Unknown target '{to}'. Use one of: {', '.join(targets)}")
    data = parse_body(await request.body(), request.headers.get("content-type"), root="")  # TODO 2
    root = "root"                                                         # TODO 3
    if target == XML and isinstance(data, dict) and len(data) == 1:
        root, data = next(iter(data.items()))                             # XML needs ONE root element
    return render(data, target, root=root)                                # TODO 4
