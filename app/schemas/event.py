from datetime import datetime

from pydantic import BaseModel, ConfigDict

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