from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.category import Category
from app.schemas.category import CategoryResponse


router = APIRouter(
    prefix="/catalog",
    tags=["Catalog"]
)

@router.get("", response_model=list[CategoryResponse])
async def get_catalog(
    db: AsyncSession = Depends(get_db)
):
    query = select(Category).order_by(Category.name.asc())

    result = await db.execute(query)

    categories = result.scalars().all()

    return categories