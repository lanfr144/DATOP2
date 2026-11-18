import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import inspect, text

from . import models  # noqa: F401  (registers the tables in Base.metadata)
from .db import Base, engine
from .routers import books

APP_VERSION = os.getenv("APP_VERSION", "0.1.0")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)     # create the tables if they don't exist
    add_missing_columns()
    yield


def add_missing_columns():
    """Tiny migration: create_all() never alters an existing table, so a books table created
    before ADR-003 gets its photo_url column here (works on PostgreSQL and SQLite)."""
    columns = {c["name"] for c in inspect(engine).get_columns("books")}
    if "photo_url" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE books ADD COLUMN photo_url VARCHAR(500)"))


# Unit 04: the former monolith now only serves books (rentals moved to rentals-service)
app = FastAPI(title="Book&Ride - books service", version=APP_VERSION, lifespan=lifespan)


@app.get("/health", tags=["health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "version": APP_VERSION}


app.include_router(books.router)
