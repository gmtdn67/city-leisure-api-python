from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.category import Category
from app.models.venue import Venue


CATEGORIES = [
    {"slug": "concerts", "name": "Концерты"},
    {"slug": "theatre", "name": "Театр"},
    {"slug": "exhibitions", "name": "Выставки"},
    {"slug": "cinema", "name": "Кино"},
    {"slug": "sport", "name": "Спорт"},
    {"slug": "festivals", "name": "Фестивали"},
    {"slug": "lectures", "name": "Лекции"},
    {"slug": "masterclasses", "name": "Мастер-классы"},
    {"slug": "quests", "name": "Квесты"},
    {"slug": "other", "name": "Другое"},
]


VENUES = [
    {
        "name": "Культурный центр",
        "address": "ул. Баумана, 10",
        "city": "Казань",
    },
    {
        "name": "Концертный зал",
        "address": "ул. Пушкина, 15",
        "city": "Казань",
    },
    {
        "name": "Городской театр",
        "address": "ул. Ленина, 20",
        "city": "Москва",
    },
    {
        "name": "Выставочный центр",
        "address": "ул. Центральная, 5",
        "city": "Москва",
    },
    {
        "name": "Дом культуры",
        "address": "пр. Мира, 12",
        "city": "Санкт-Петербург",
    },
]


async def seed_categories(session):
    for item in CATEGORIES:
        result = await session.execute(
            select(Category).where(Category.slug == item["slug"])
        )

        category = result.scalar_one_or_none()

        if category is None:
            session.add(Category(**item))


async def seed_venues(session):
    for item in VENUES:
        result = await session.execute(
            select(Venue).where(
                Venue.name == item["name"],
                Venue.address == item["address"],
                Venue.city == item["city"],
            )
        )

        venue = result.scalar_one_or_none()

        if venue is None:
            session.add(Venue(**item))


async def main():
    async with AsyncSessionLocal() as session:
        await seed_categories(session)
        await seed_venues(session)

        await session.commit()

    print("Seed completed successfully!")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())