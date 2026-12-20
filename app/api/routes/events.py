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
from app.schemas.event import EventListResponse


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
    # Базовый запрос: только опубликованные мероприятия
    query = select(Event).where(
        Event.status == EventStatus.PUBLISHED
    )

    # Фильтрация по городу
    if city:
        query = query.where(Event.city == city)

    # Фильтрация по категории
    if category:
        query = query.where(
            Event.categories.any(Category.slug == category)
        )

    # Фильтрация по датам
    if date_from:
        query = query.where(Event.startsAt >= date_from)

    if date_to:
        query = query.where(Event.startsAt <= date_to)

    # Фильтрация по цене
    if min_price is not None:
        query = query.where(Event.price >= min_price)

    if max_price is not None:
        query = query.where(Event.price <= max_price)

    # Получаем общее количество подходящих мероприятий
    count_query = select(func.count()).select_from(query.subquery())

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Сортировка
    sort_column = {
        "startsAt": Event.startsAt,
        "price": Event.price,
        "createdAt": Event.createdAt,
    }[sort_by]

    if sort_order == "desc":
        query = query.order_by(sort_column.desc().nullslast())
    else:
        query = query.order_by(sort_column.asc().nullslast())

    # Пагинация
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