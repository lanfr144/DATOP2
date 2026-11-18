from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..db import engine, get_db
from ..models import Book
from ..photos import delete_photo, save_photo
from .. import dbview, transfer
from ..schemas import BookIn, BookOut, BookUpdate

router = APIRouter(prefix="/books", tags=["books"])


def book_query(search: str | None, author: str | None, min_stock: int | None = None):
    """The search restrictions, shared by the list, the export and the import."""
    query = select(Book).order_by(Book.id)
    if search:                         # title OR author, case-insensitive
        pattern = f"%{search}%"
        query = query.where(or_(Book.title.ilike(pattern), Book.author.ilike(pattern)))
    if author:                         # stretch goal: GET /books?author=Orwell
        query = query.where(Book.author.ilike(f"%{author}%"))
    if min_stock is not None:
        query = query.where(Book.stock >= min_stock)
    return query


@router.get("", response_model=list[BookOut])
def list_books(search: str | None = None, author: str | None = None,
               min_stock: int | None = Query(default=None, ge=0), db: Session = Depends(get_db)):
    return db.scalars(book_query(search, author, min_stock)).all()


# ---------- export / import (declared BEFORE "/{book_id}": "export" is not a book id) ----------
@router.get("/export")
def export_books(fmt: Literal["json", "xml"] = Query(default="json", alias="format"),
                 search: str | None = None, author: str | None = None,
                 min_stock: int | None = Query(default=None, ge=0), db: Session = Depends(get_db)):
    """Download the books matching the filters, as a JSON or XML file."""
    books = db.scalars(book_query(search, author, min_stock)).all()
    filters = {k: v for k, v in {"search": search, "author": author, "min_stock": min_stock}.items()
               if v not in (None, "")}
    body, media, name = transfer.render(books, fmt, filters)
    return Response(body, media_type=f"{media}; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/import")
def import_books(file: UploadFile = File(...), mode: Literal["merge", "replace"] = "merge",
                 confirm: bool = False, search: str | None = None, author: str | None = None,
                 min_stock: int | None = Query(default=None, ge=0), db: Session = Depends(get_db)):
    """Import a JSON/XML file. Only the books matching the filters are imported."""
    items = transfer.parse(file.file.read(transfer.MAX_IMPORT_BYTES + 1), file.filename, file.content_type)
    if mode == "replace" and not confirm:
        raise HTTPException(400, "mode=replace deletes the books matching the filters first: add confirm=true")
    report = {"mode": mode, "received": len(items), "created": 0, "updated": 0, "skipped": 0,
              "deleted": 0, "errors": [], "warnings": []}
    rows = []
    for index, item in enumerate(items):
        data, error, warning = transfer.validate(item)
        if error:
            report["errors"].append({"index": index, "error": error})
        elif not transfer.matches(data, search, author, min_stock):
            report["skipped"] += 1             # outside the restrictions
        else:
            rows.append(data)
            if warning:
                report["warnings"].append({"index": index, "warning": warning})
    old_photos = []
    if mode == "replace":                      # only the books inside the restrictions
        for book in db.scalars(book_query(search, author, min_stock)).all():
            old_photos.append(book.photo_url)
            db.delete(book)
            report["deleted"] += 1
        db.flush()
    for data in rows:                          # merge on title + author (case-insensitive)
        book = db.scalar(select(Book).where(func.lower(Book.title) == data["title"].lower(),
                                            func.lower(Book.author) == data["author"].lower()))
        if book:
            book.stock = data["stock"]
            if data.get("photo_url"):
                book.photo_url = data["photo_url"]
            report["updated"] += 1
        else:
            db.add(Book(**data))
            report["created"] += 1
    db.commit()
    kept = {d.get("photo_url") for d in rows}
    for url in old_photos:                     # files of deleted books, unless re-imported
        if url not in kept:
            delete_photo(url)
    return report


# ---------- read-only view of the books database (declared before "/{book_id}") ----------
@router.get("/database")
def view_database(table: str | None = None, limit: int = Query(default=50, ge=1, le=500),
                  offset: int = Query(default=0, ge=0)):
    """Tables, columns, row count and rows of THIS service's database (API key at the gateway)."""
    return dbview.describe(engine, "books", table, limit, offset)


@router.get("/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookIn, response: Response, db: Session = Depends(get_db)):
    book = Book(**payload.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)          # reload to get the id generated by the database
    # HTTP cheat sheet (Unit 04bis): "Created something -> 201 + Location: /books/43"
    response.headers["Location"] = f"/books/{book.id}"
    return book


@router.put("/{book_id}", response_model=BookOut)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db)):
    # TODO 1 (done): load the book -> 404 if None
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    # TODO 2 (done): only the fields sent by the client (exclude_unset=True)
    old_photo = book.photo_url
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    # TODO 3 (done): save and return the updated book
    db.commit()
    db.refresh(book)
    if book.photo_url != old_photo:
        delete_photo(old_photo)           # an uploaded file replaced by a link: remove the file
    return book


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    # TODO (done): 404 if the book does not exist, otherwise delete + commit
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    photo = book.photo_url
    db.delete(book)
    db.commit()
    delete_photo(photo)                   # no orphan file on the file server
    return Response(status_code=status.HTTP_204_NO_CONTENT)   # 204 = success, empty body


# ---------- photo (ADR-003): the file goes to the file server, the database keeps its URL ----------
@router.put("/{book_id}/photo", response_model=BookOut)
def upload_book_photo(book_id: int, photo: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload (or replace) the cover: multipart/form-data, field \"photo\", JPEG/PNG/WebP."""
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    old_photo = book.photo_url
    book.photo_url = save_photo(photo, "books", f"book-{book_id}")   # 415 / 413 if invalid
    db.commit()
    db.refresh(book)
    delete_photo(old_photo)               # file deleted only once the database points to the new one
    return book


@router.delete("/{book_id}/photo", status_code=status.HTTP_204_NO_CONTENT)
def delete_book_photo(book_id: int, db: Session = Depends(get_db)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    old_photo, book.photo_url = book.photo_url, None
    db.commit()
    delete_photo(old_photo)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
