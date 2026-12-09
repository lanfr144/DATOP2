"""Livres : lecture publique, écriture réservée au rôle admin (Unit 07), photos et import/export (Unit 04)."""
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .. import transfer
from ..db import get_db
from ..models import Book
from ..photos import delete_photo, save_photo
from ..schemas import BookIn, BookOut, BookUpdate
from ..security import require_admin

router = APIRouter(prefix="/books", tags=["books"])


def book_query(search: str | None, author: str | None, min_stock: int | None = None):
    """Les restrictions de recherche, communes à la liste, à l'export et à l'import."""
    query = select(Book).order_by(Book.id)
    if search:                         # titre OU auteur, sans tenir compte de la casse
        pattern = f"%{search}%"
        query = query.where(or_(Book.title.ilike(pattern), Book.author.ilike(pattern)))
    if author:
        query = query.where(Book.author.ilike(f"%{author}%"))
    if min_stock is not None:
        query = query.where(Book.stock >= min_stock)
    return query


@router.get("", response_model=list[BookOut])
def list_books(search: str | None = None, author: str | None = None,
               min_stock: int | None = Query(default=None, ge=0), db: Session = Depends(get_db)):
    return db.scalars(book_query(search, author, min_stock)).all()


# ---------- export / import (déclarés AVANT "/{book_id}" : "export" n'est pas un id) ----------
@router.get("/export")
def export_books(fmt: Literal["json", "xml"] = Query(default="json", alias="format"),
                 search: str | None = None, author: str | None = None,
                 min_stock: int | None = Query(default=None, ge=0), db: Session = Depends(get_db)):
    """Télécharge les livres filtrés en JSON ou XML (public, comme la lecture)."""
    books = db.scalars(book_query(search, author, min_stock)).all()
    filters = {k: v for k, v in {"search": search, "author": author, "min_stock": min_stock}.items()
               if v not in (None, "")}
    body, media, name = transfer.render(books, fmt, filters)
    return Response(body, media_type=f"{media}; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/import")
def import_books(file: UploadFile = File(...), mode: Literal["merge", "replace"] = "merge",
                 confirm: bool = False, search: str | None = None, author: str | None = None,
                 min_stock: int | None = Query(default=None, ge=0), db: Session = Depends(get_db),
                 _admin=Depends(require_admin)):
    """Importe un fichier JSON/XML (admin : modifie beaucoup de lignes d'un coup)."""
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
            report["skipped"] += 1             # hors des restrictions
        else:
            rows.append(data)
            if warning:
                report["warnings"].append({"index": index, "warning": warning})
    old_photos = []
    if mode == "replace":                      # seulement les livres dans les restrictions
        for book in db.scalars(book_query(search, author, min_stock)).all():
            old_photos.append(book.photo_url)
            db.delete(book)
            report["deleted"] += 1
        db.flush()
    for data in rows:                          # fusion sur titre + auteur (sans casse)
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
    for url in old_photos:                     # fichiers des livres supprimés, sauf s'ils sont ré-importés
        if url not in kept:
            delete_photo(url)
    return report


@router.get("/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


# ---------- écriture : rôle admin (401 sans jeton, 403 pour un utilisateur normal) ----------
@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookIn, response: Response, db: Session = Depends(get_db),
                _admin=Depends(require_admin)):
    book = Book(**payload.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)          # recharge pour obtenir l'id généré par la base
    response.headers["Location"] = f"/books/{book.id}"      # 201 + Location (fiche HTTP, Unit 04bis)
    return book


@router.put("/{book_id}", response_model=BookOut)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    old_photo = book.photo_url
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    if book.photo_url != old_photo:
        delete_photo(old_photo)           # un fichier envoyé remplacé par un lien : on supprime le fichier
    return book


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    photo = book.photo_url
    db.delete(book)
    db.commit()
    delete_photo(photo)                   # pas de fichier orphelin sur le serveur de fichiers
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- photo (ADR-003) : le fichier va au serveur de fichiers, la base garde son URL ----------
@router.put("/{book_id}/photo", response_model=BookOut)
def upload_book_photo(book_id: int, photo: UploadFile = File(...), db: Session = Depends(get_db),
                      _admin=Depends(require_admin)):
    """Envoie (ou remplace) la couverture : multipart/form-data, champ "photo", JPEG/PNG/WebP."""
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    old_photo = book.photo_url
    book.photo_url = save_photo(photo, "books", f"book-{book_id}")   # 415 / 413 si invalide
    db.commit()
    db.refresh(book)
    delete_photo(old_photo)               # le fichier n'est supprimé qu'une fois la base à jour
    return book


@router.delete("/{book_id}/photo", status_code=status.HTTP_204_NO_CONTENT)
def delete_book_photo(book_id: int, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    old_photo, book.photo_url = book.photo_url, None
    db.commit()
    delete_photo(old_photo)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
