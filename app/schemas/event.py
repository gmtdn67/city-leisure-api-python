from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.enums import EventStatus
from app.schemas.category import CategoryResponse
from app.schemas.venue import VenueResponse


class EventResponse(BaseModel):
    id: int
    title: str
    description: str | None

    startsAt: datetime | None
    endsAt: datetime | None

    price: int | None
    ageRating: int | None
    city: str | None

    status: EventStatus
    hiddenReason: str | None

    ownerId: int
    venueId: int | None

    venue: VenueResponse | None
    categories: list[CategoryResponse]

    createdAt: datetime
    updatedAt: datetime

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    items: list[EventResponse]
    total: int
    page: int
    pageSize: int

class CreateEventRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None

    startsAt: datetime | None = None
    endsAt: datetime | None = None

    price: int | None = Field(default=None, ge=0)
    ageRating: int | None = Field(default=None, ge=0)

    city: str | None = None
    venueId: int | None = None

    categoryIds: list[int] = Field(default_factory=list)

    @field_validator("startsAt", "endsAt")
    @classmethod
    def normalize_datetime(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None

        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)

        return value


class MyEventsResponse(BaseModel):
    items: list[EventResponse]
    total: int
    page: int
    pageSize: int

from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


class UpdateEventRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    startsAt: datetime | None = None
    endsAt: datetime | None = None
    price: int | None = Field(default=None, ge=0)
    ageRating: int | None = Field(default=None, ge=0)
    city: str | None = None
    venueId: int | None = None
    categoryIds: list[int] | None = None

class HideEventRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Reason cannot be empty")

        return value