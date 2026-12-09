"""Tables de Book&Ride unifié : Book (+photo), Rental, Bike (+photo), User (Unit 07)."""
from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(120))
    stock: Mapped[int] = mapped_column(default=0)
    # ADR-003 : on ne stocke QUE le point d'accès de la photo, jamais l'image
    photo_url: Mapped[str | None] = mapped_column(String(500))


class Rental(Base):
    __tablename__ = "rentals"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    bike_id: Mapped[str] = mapped_column(String(20))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    total_minutes: Mapped[int | None]
    price_eur: Mapped[float | None]


class Bike(Base):
    """Un vélo et sa photo (ADR-003) : la première photo enregistre le vélo."""
    __tablename__ = "bikes"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)     # ex. BIKE-01
    photo_url: Mapped[str | None] = mapped_column(String(500))


class User(Base):                                                      # Unit 07
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))            # JAMAIS le mot de passe
    role: Mapped[str] = mapped_column(String(20), default="user")      # "user" ou "admin"
