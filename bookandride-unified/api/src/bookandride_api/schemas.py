from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Une photo peut être un lien externe ; un envoi de fichier passe par PUT /books/{id}/photo (ADR-003)
EXTERNAL_URL = r"^https?://\S+$"


# ---------- livres (Unit 03 + ADR-003) ----------
class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=120)
    stock: int = Field(default=0, ge=0)
    photo_url: str | None = Field(default=None, max_length=500, pattern=EXTERNAL_URL)


class BookUpdate(BaseModel):          # tous les champs optionnels : on n'envoie que ce qui change
    title: str | None = Field(default=None, min_length=1, max_length=200)
    author: str | None = Field(default=None, min_length=1, max_length=120)
    stock: int | None = Field(default=None, ge=0)
    photo_url: str | None = Field(default=None, max_length=500, pattern=EXTERNAL_URL)


class BookImport(BaseModel):          # un livre d'un fichier importé (photo_url vérifiée à part)
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=120)
    stock: int = Field(default=0, ge=0)


class BookOut(BookIn):
    model_config = ConfigDict(from_attributes=True)   # lit les objets SQLAlchemy
    id: int
    photo_url: str | None = None      # lien externe ou "/photos/books/..." (fichier envoyé)


# ---------- locations ----------
class RentalStart(BaseModel):
    bike_id: str = Field(pattern=r"^BIKE-\d{2,}$")    # ex. BIKE-01


class RentalStop(BaseModel):
    rental_id: int


# ---------- Unit 07 : authentification ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int                                  # secondes


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: str
