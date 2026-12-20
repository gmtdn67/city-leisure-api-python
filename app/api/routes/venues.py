from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.venue import Venue
from app.schemas.venue import VenueResponse


router = APIRouter(
    prefix="/venues",
    tags=["Venues"],
)


@router.get("", response_model=list[VenueResponse])
async def get_venues(
    city: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Venue)

    if city:
        query = query.where(Venue.city == city)

    result = await db.execute(query)

    venues = result.scalars().all()

    return venues