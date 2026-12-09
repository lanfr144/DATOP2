"""One model = one source of truth. The JSON Schema in schemas/ is generated from it."""
from pydantic import BaseModel, ConfigDict, Field


class BookIn(BaseModel):
    """What a client sends (no id: the server chooses it)."""
    model_config = ConfigDict(extra="forbid")          # unknown field -> 422

    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=120)
    price: float = Field(ge=0)
    stock: int = Field(default=0, ge=0)
    # Checkpoint 3: optional ISBN-13 for partners, 978 or 979 followed by 10 digits.
    isbn: str | None = Field(default=None, pattern=r"^97[89][0-9]{10}$")


class Book(BookIn):
    """What the API returns: the fields of BookIn + the id chosen by the server."""
    id: int = Field(gt=0)
