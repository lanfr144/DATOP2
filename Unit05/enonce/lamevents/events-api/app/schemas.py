import datetime as dt          # 'dt.date' because one field is also called 'date'

from pydantic import BaseModel, ConfigDict, Field


# ---------- events ----------
class EventIn(BaseModel):                       # what the client sends (Unit 02b)
    # CP2 DONE: validation rules with Field(...) -> invalid body = 422 automatically
    title: str = Field(min_length=3, max_length=100)
    date: dt.date
    location: str = Field(min_length=2, max_length=100)
    outdoor: bool = False
    capacity: int = Field(ge=1, le=500)


class EventUpdate(BaseModel):                   # PUT: every field optional
    title: str | None = Field(default=None, min_length=3, max_length=100)
    date: dt.date | None = None
    location: str | None = Field(default=None, min_length=2, max_length=100)
    outdoor: bool | None = None
    capacity: int | None = Field(default=None, ge=1, le=500)


class EventOut(EventIn):                        # what the API returns
    model_config = ConfigDict(from_attributes=True)
    id: int


class EventDetail(EventOut):                    # GET /events/{id}: + weather (Checkpoint 4)
    weather: dict | None = None


# ---------- registrations ----------
class RegistrationIn(BaseModel):
    student_name: str = Field(min_length=2, max_length=80)
    class_name: str = Field(min_length=2, max_length=10)


class RegistrationOut(RegistrationIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
