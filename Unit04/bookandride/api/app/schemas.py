from pydantic import BaseModel, ConfigDict, Field

# a client may give the photo as an external link; an upload goes through PUT /books/{id}/photo
EXTERNAL_URL = r"^https?://\S+$"


class BookIn(BaseModel):              # body of POST /books (all fields validated)
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=120)
    stock: int = Field(default=0, ge=0)
    photo_url: str | None = Field(default=None, max_length=500, pattern=EXTERNAL_URL)


class BookUpdate(BaseModel):          # every field optional: send only what changes
    title: str | None = Field(default=None, min_length=1, max_length=200)
    author: str | None = Field(default=None, min_length=1, max_length=120)
    stock: int | None = Field(default=None, ge=0)
    photo_url: str | None = Field(default=None, max_length=500, pattern=EXTERNAL_URL)


class BookImport(BaseModel):          # one book of an imported file (photo_url checked separately)
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=120)
    stock: int = Field(default=0, ge=0)


class BookOut(BookIn):
    model_config = ConfigDict(from_attributes=True)   # read from SQLAlchemy objects
    id: int
    photo_url: str | None = None      # external URL or "/photos/books/..." (uploaded file)


# Unit 04: RentalStart / RentalStop moved to rentals-service/app/schemas.py
