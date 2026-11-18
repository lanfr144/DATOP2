"""
Export / import of books as JSON or XML (with the same filters as the search).

- Export: GET  /books/export?format=json|xml&search=&author=&min_stock=
- Import: POST /books/import  (multipart, field "file"; mode=merge|replace; same filters)
  merge   : a book with the same title + author is updated, otherwise created
  replace : the books matching the filters are deleted first (needs confirm=true)
Photos are exported as their access point (photo_url, ADR-003): the image files stay on the file server.
"""
import json
from datetime import datetime, timezone
from xml.etree.ElementTree import Element, SubElement, indent, tostring

from defusedxml.ElementTree import fromstring as parse_xml   # safe parser: no XXE, no "billion laughs"
from fastapi import HTTPException
from pydantic import ValidationError

from .photos import PHOTOS_DIR, PHOTOS_URL
from .schemas import BookImport

FIELDS = ("title", "author", "stock", "photo_url")
MAX_IMPORT_BYTES = 5 * 1024 * 1024
MAX_IMPORT_ITEMS = 5000


def book_dict(book) -> dict:
    return {"id": book.id, **{f: getattr(book, f) for f in FIELDS}}


def render(books: list, fmt: str, filters: dict) -> tuple[bytes, str, str]:
    """Return (body, media type, file name) for an export."""
    stamp = datetime.now(timezone.utc)
    name = f"books-{stamp:%Y%m%d-%H%M%S}.{fmt}"
    if fmt == "json":
        doc = {"exported_at": stamp.isoformat(timespec="seconds"), "filters": filters,
               "count": len(books), "books": [book_dict(b) for b in books]}
        return json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"), "application/json", name
    root = Element("books", exported_at=stamp.isoformat(timespec="seconds"), count=str(len(books)),
                   **{k: str(v) for k, v in filters.items()})
    for b in books:
        node = SubElement(root, "book", id=str(b.id))
        for f in FIELDS:
            value = getattr(b, f)
            if value is not None:
                SubElement(node, f).text = str(value)
    indent(root)
    body = '<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(root, encoding="unicode") + "\n"
    return body.encode("utf-8"), "application/xml", name


def parse(raw: bytes, filename: str | None, content_type: str | None) -> list[dict]:
    """Read an uploaded JSON or XML file into a list of plain dicts (400 if unreadable)."""
    if len(raw) > MAX_IMPORT_BYTES:
        raise HTTPException(413, f"Import file larger than {MAX_IMPORT_BYTES // (1024 * 1024)} MB")
    is_xml = (filename or "").lower().endswith(".xml") or "xml" in (content_type or "") \
        or raw.lstrip().startswith(b"<")
    try:
        if is_xml:
            root = parse_xml(raw)
            nodes = root.findall("book") if root.tag == "books" else [root] if root.tag == "book" else None
            if nodes is None:
                raise ValueError("the root element must be <books> (or <book>)")
            items = [{child.tag: (child.text or "").strip() for child in node} for node in nodes]
        else:
            data = json.loads(raw.decode("utf-8-sig"))
            items = data.get("books") if isinstance(data, dict) else data
            if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
                raise ValueError('expected a list of books, or an object with a "books" list')
    except HTTPException:
        raise
    except Exception as exc:                          # JSON / XML syntax, encoding, structure
        raise HTTPException(400, f"Invalid {'XML' if is_xml else 'JSON'} file: {exc}") from exc
    if len(items) > MAX_IMPORT_ITEMS:
        raise HTTPException(413, f"Too many books in one import (max {MAX_IMPORT_ITEMS})")
    return items


def validate(item: dict) -> tuple[dict | None, str | None, str | None]:
    """Return (clean data, error, warning). A local photo is kept only if its file still exists."""
    item = {k: v for k, v in item.items() if k in FIELDS and v not in ("", None)}
    photo = item.pop("photo_url", None)
    try:
        data = BookImport(**item).model_dump()
    except ValidationError as exc:
        return None, "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in exc.errors()), None
    warning = None
    if photo:
        photo = str(photo)
        if photo.startswith(("http://", "https://")) and len(photo) <= 500:
            data["photo_url"] = photo
        elif photo.startswith(PHOTOS_URL + "/books/") and (PHOTOS_DIR / photo[len(PHOTOS_URL) + 1:]).is_file():
            data["photo_url"] = photo
        else:
            warning = f"photo ignored (file not found or invalid link): {photo[:80]}"
    return data, None, warning


def matches(data: dict, search: str | None, author: str | None, min_stock: int | None) -> bool:
    """Same restrictions as the export, applied to the books of the imported file."""
    if search and search.lower() not in f"{data['title']} {data['author']}".lower():
        return False
    if author and author.lower() not in data["author"].lower():
        return False
    return min_stock is None or data["stock"] >= min_stock
