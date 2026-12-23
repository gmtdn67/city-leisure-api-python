from datetime import datetime
from typing import Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.models.category import Category
from app.models.enums import EventStatus
from app.models.event import Event
from app.schemas.event import EventListResponse, HideEventRequest
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.dependencies import get_db, get_optional_current_user
from app.api.permissions import require_role
from app.models.user import User
from app.models.venue import Venue
from app.models.category import Category
from app.models.event import Event
from app.models.enums import Role, EventStatus
from app.schemas.event import CreateEventRequest, EventResponse, MyEventsResponse
from fastapi import Depends, HTTPException, Query, status
from app.schemas.event import UpdateEventRequest

router = APIRouter(
    prefix="/events",
    tags=["Events"],
)


@router.get("", response_model=EventListResponse)
async def get_events(
    city: str | None = None,
    category: str | None = None,
    date_from: datetime | None = Query(default=None, alias="dateFrom"),
    date_to: datetime | None = Query(default=None, alias="dateTo"),
    min_price: int | None = Query(default=None, alias="minPrice", ge=0),
    max_price: int | None = Query(default=None, alias="maxPrice", ge=0),
    sort_by: Literal["startsAt", "price", "createdAt"] = Query(
        default="startsAt",
        alias="sortBy",
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="asc",
        alias="sortOrder",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, alias="pageSize", ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(Event).where(
        Event.status == EventStatus.PUBLISHED
    )

    if city:
        query = query.where(Event.city == city)

    if category:
        query = query.where(
            Event.categories.any(Category.slug == category)
        )

    if date_from:
        query = query.where(Event.startsAt >= date_from)

    if date_to:
        query = query.where(Event.startsAt <= date_to)

    if min_price is not None:
        query = query.where(Event.price >= min_price)

    if max_price is not None:
        query = query.where(Event.price <= max_price)

    count_query = select(func.count()).select_from(query.subquery())

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    sort_column = {
        "startsAt": Event.startsAt,
        "price": Event.price,
        "createdAt": Event.createdAt,
    }[sort_by]

    if sort_order == "desc":
        query = query.order_by(sort_column.desc().nullslast())
    else:
        query = query.order_by(sort_column.asc().nullslast())

    offset = (page - 1) * page_size

    query = (
        query
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
        .offset(offset)
        .limit(page_size)
    )

    result = await db.execute(query)
    events = result.scalars().all()

    return EventListResponse(
        items=events,
        total=total,
        page=page,
        pageSize=page_size,
    )

@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_event(
    data: CreateEventRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(Role.ORGANIZER)),
):
    venue = None

    if data.venueId is not None:
        result = await db.execute(
            select(Venue).where(Venue.id == data.venueId)
        )
        venue = result.scalar_one_or_none()

        if venue is None:
            raise HTTPException(
                status_code=404,
                detail="Venue not found",
            )

    categories = []

    if data.categoryIds:
        result = await db.execute(
            select(Category).where(Category.id.in_(data.categoryIds))
        )
        categories = list(result.scalars().all())

        if len(categories) != len(set(data.categoryIds)):
            raise HTTPException(
                status_code=404,
                detail="One or more categories not found",
            )

    event = Event(
        title=data.title,
        description=data.description,
        startsAt=data.startsAt,
        endsAt=data.endsAt,
        price=data.price,
        ageRating=data.ageRating,
        city=data.city,
        status=EventStatus.DRAFT,
        ownerId=current_user.id,
        venueId=venue.id if venue else None,
        categories=categories,
    )

    db.add(event)
    await db.commit()

    result = await db.execute(
        select(Event)
        .where(Event.id == event.id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories)
        )
    )

    event = result.scalar_one()

    return event

@router.get("/my", response_model=MyEventsResponse)
async def get_my_events(
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(Role.ORGANIZER)),
):
    count_result = await db.execute(
        select(func.count(Event.id)).where(
            Event.ownerId == current_user.id
        )
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(Event)
        .where(Event.ownerId == current_user.id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
        .order_by(Event.createdAt.desc())
        .offset((page - 1) * pageSize)
        .limit(pageSize)
    )

    events = result.scalars().all()

    return {
        "items": events,
        "total": total,
        "page": page,
        "pageSize": pageSize,
    }

@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    event = result.scalar_one_or_none()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    if event.status == EventStatus.PUBLISHED:
        return event

    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    if current_user.role == Role.MODERATOR:
        return event

    if (
        current_user.role == Role.ORGANIZER
        and event.ownerId == current_user.id
    ):
        return event

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Event not found",
    )

@router.patch("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    data: UpdateEventRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(Role.ORGANIZER)),
):
    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    event = result.scalar_one_or_none()

    if event is None or event.ownerId != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    if "venueId" in update_data:
        venue_id = update_data.pop("venueId")

        if venue_id is None:
            event.venueId = None
        else:
            venue_result = await db.execute(
                select(Venue).where(Venue.id == venue_id)
            )
            venue = venue_result.scalar_one_or_none()

            if venue is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Venue not found",
                )

            event.venueId = venue.id

    if "categoryIds" in update_data:
        category_ids = update_data.pop("categoryIds")

        if category_ids is None:
            event.categories = []
        else:
            category_result = await db.execute(
                select(Category).where(Category.id.in_(category_ids))
            )
            categories = list(category_result.scalars().all())

            if len(categories) != len(set(category_ids)):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="One or more categories not found",
                )

            event.categories = categories

    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()

    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    return result.scalar_one()

@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(Role.ORGANIZER))
):
    result = await db.execute(
        select(Event).where(Event.id == event_id)
    )

    event = result.scalar_one_or_none()

    if event is None or event.ownerId != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    await db.delete(event)
    await db.commit()

    return None

@router.post("/{event_id}/publish", response_model=EventResponse)
async def publish_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(Role.ORGANIZER)),
):
    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    event = result.scalar_one_or_none()

    if event is None or event.ownerId != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    if event.status != EventStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft events can be published",
        )

    missing_fields = []

    if not event.title or not event.title.strip():
        missing_fields.append("title")

    if not event.description or not event.description.strip():
        missing_fields.append("description")

    if event.startsAt is None:
        missing_fields.append("startsAt")

    if event.endsAt is None:
        missing_fields.append("endsAt")

    if event.price is None:
        missing_fields.append("price")

    if event.ageRating is None:
        missing_fields.append("ageRating")

    if not event.city or not event.city.strip():
        missing_fields.append("city")

    if event.venueId is None or event.venue is None:
        missing_fields.append("venueId")

    if not event.categories:
        missing_fields.append("categories")

    if missing_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INCOMPLETE_EVENT",
                "message": "Event cannot be published. Required fields are missing.",
                "missingFields": missing_fields,
            },
        )

    if event.endsAt <= event.startsAt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_EVENT_DATES",
                "message": "Event end date must be later than start date.",
            },
        )

    event.status = EventStatus.PUBLISHED

    await db.commit()

    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    return result.scalar_one()

@router.post("/{event_id}/hide", response_model=EventResponse)
async def hide_event(
    event_id: int,
    data: HideEventRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(Role.MODERATOR)),
):
    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    event = result.scalar_one_or_none()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    if event.status != EventStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only published events can be hidden",
        )

    event.status = EventStatus.HIDDEN
    event.hiddenReason = data.reason

    await db.commit()

    result = await db.execute(
        select(Event)
        .where(Event.id == event_id)
        .options(
            selectinload(Event.venue),
            selectinload(Event.categories),
        )
    )

    return result.scalar_one()