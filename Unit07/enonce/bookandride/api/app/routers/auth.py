import os

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut
from ..security import (JWT_EXPIRE_MIN, create_access_token, get_current_user,
                        hash_password, verify_password)

router = APIRouter(prefix="/auth", tags=["auth"])
ADMIN_EMAILS = {e.strip().lower()
                for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="E-mail already registered")
    user = User(email=email, password_hash=hash_password(payload.password),
                role="admin" if email in ADMIN_EMAILS else "user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user                                      # UserOut: the hash never leaves the API


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    """CP2 - exchange e-mail + password for a short-lived JWT."""
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    # SAME message and SAME code for "unknown e-mail" and "wrong password": the answer
    # must not tell an attacker which e-mails exist (user enumeration, OWASP API2).
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid e-mail or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return TokenOut(access_token=create_access_token(user), expires_in=JWT_EXPIRE_MIN * 60)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
