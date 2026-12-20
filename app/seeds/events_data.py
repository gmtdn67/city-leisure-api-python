from datetime import datetime, timedelta

import bcrypt
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.venue import Venue
from app.models.category import Category
from app.models.event import Event
from app.models.enums import Role, EventStatus


USERS = [
    {
        "email": "organizer@example.com",
        "password": "Organizer123!",
        "role": Role.ORGANIZER,
    },
    {
        "email": "moderator@example.com",
        "password": "Moderator123!",
        "role": Role.MODERATOR,
    },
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
    {
        "name": "Лофт пространство",
        "address": "ул. Рубинштейна, 8",
        "city": "Санкт-Петербург",
    },
    {
        "name": "Арт-пространство",
        "address": "ул. Большая Покровская, 25",
        "city": "Нижний Новгород",
    },
    {
        "name": "Конгресс-холл",
        "address": "ул. Родионова, 15",
        "city": "Нижний Новгород",
    },
    {
        "name": "Центр культуры",
        "address": "пр. Ленина, 30",
        "city": "Екатеринбург",
    },
    {
        "name": "Городская площадка",
        "address": "ул. Малышева, 40",
        "city": "Екатеринбург",
    },
]

EVENTS = [
    ("Большой музыкальный концерт", "concerts", "Казань", "Концертный зал", "published", 150000, 12, 3),
    ("Вечер классической музыки", "concerts", "Казань", "Культурный центр", "published", 90000, 6, 5),
    ("Театральная постановка", "theatre", "Казань", "Культурный центр", "published", 120000, 16, 7),
    ("Выставка современного искусства", "exhibitions", "Казань", "Культурный центр", "published", 50000, 0, 9),
    ("Городской фестиваль", "festivals", "Казань", "Концертный зал", "draft", 0, 0, 12),
    ("Мастер-класс по живописи", "masterclasses", "Казань", "Культурный центр", "published", 200000, 12, 14),
    ("Рок-фестиваль", "festivals", "Москва", "Выставочный центр", "published", 250000, 16, 4),
    ("Спектакль современной драмы", "theatre", "Москва", "Городской театр", "published", 180000, 16, 6),
    ("Выставка фотографии", "exhibitions", "Москва", "Выставочный центр", "published", 70000, 6, 8),
    ("Открытая лекция об искусстве", "lectures", "Москва", "Выставочный центр", "published", 0, 12, 10),
    ("Кинопоказ под открытым небом", "cinema", "Москва", "Городской театр", "hidden", 50000, 12, 13),
    ("Городской турнир по шахматам", "sport", "Москва", "Городской театр", "published", 30000, 6, 15),
    ("Джазовый вечер", "concerts", "Санкт-Петербург", "Дом культуры", "published", 130000, 12, 2),
    ("Ночь в музее", "exhibitions", "Санкт-Петербург", "Лофт пространство", "published", 80000, 6, 4),
    ("Иммерсивный спектакль", "theatre", "Санкт-Петербург", "Дом культуры", "published", 220000, 18, 6),
    ("Кинопоказ авторского кино", "cinema", "Санкт-Петербург", "Лофт пространство", "draft", 100000, 16, 9),
    ("Лекция по истории города", "lectures", "Санкт-Петербург", "Дом культуры", "published", 0, 12, 11),
    ("Музыкальный фестиваль", "festivals", "Санкт-Петербург", "Лофт пространство", "published", 300000, 16, 16),
    ("Городской квест", "quests", "Нижний Новгород", "Арт-пространство", "published", 60000, 12, 3),
    ("Выставка молодых художников", "exhibitions", "Нижний Новгород", "Арт-пространство", "published", 40000, 0, 5),
    ("Спортивный фестиваль", "sport", "Нижний Новгород", "Конгресс-холл", "published", 100000, 6, 8),
    ("Мастер-класс по фотографии", "masterclasses", "Нижний Новгород", "Арт-пространство", "hidden", 150000, 16, 11),
    ("Вечер настольных игр", "other", "Нижний Новгород", "Конгресс-холл", "published", 20000, 6, 14),
    ("Научно-популярная лекция", "lectures", "Нижний Новгород", "Конгресс-холл", "draft", 0, 12, 17),
    ("Концерт молодых исполнителей", "concerts", "Екатеринбург", "Центр культуры", "published", 80000, 12, 2),
    ("Театральный фестиваль", "theatre", "Екатеринбург", "Городская площадка", "published", 160000, 16, 5),
    ("Городской марафон", "sport", "Екатеринбург", "Городская площадка", "published", 50000, 6, 8),
    ("Выставка цифрового искусства", "exhibitions", "Екатеринбург", "Центр культуры", "published", 90000, 12, 11),
    ("Квест по истории города", "quests", "Екатеринбург", "Городская площадка", "published", 70000, 12, 14),
    ("Фестиваль уличной культуры", "festivals", "Екатеринбург", "Центр культуры", "hidden", 120000, 16, 18),
]

async def seed_users(session):
    for item in USERS:
        result = await session.execute(
            select(User).where(User.email == item["email"])
        )

        user = result.scalar_one_or_none()

        if user is None:
            password_hash = bcrypt.hashpw(
                item["password"].encode(),
                bcrypt.gensalt(),
            ).decode()

            user = User(
                email=item["email"],
                passwdHash=password_hash,
                role=item["role"],
            )

            session.add(user)

    await session.flush()


async def seed_venues(session):
    for item in VENUES:
        result = await session.execute(
            select(Venue).where(
                Venue.name == item["name"],
                Venue.address == item["address"],
                Venue.city == item["city"],
            )
        )

        if result.scalar_one_or_none() is None:
            session.add(Venue(**item))

    await session.flush()


async def seed_events(session):
    organizer_result = await session.execute(
        select(User).where(
            User.email == "organizer@example.com"
        )
    )
    organizer = organizer_result.scalar_one()

    categories_result = await session.execute(select(Category))
    categories = {
        category.slug: category
        for category in categories_result.scalars().all()
    }

    venues_result = await session.execute(select(Venue))
    venues = {
        (venue.city, venue.name): venue
        for venue in venues_result.scalars().all()
    }

    for (
        title,
        category_slug,
        city,
        venue_name,
        status,
        price,
        age_rating,
        days_from_now,
    ) in EVENTS:

        existing_result = await session.execute(
            select(Event).where(Event.title == title)
        )

        if existing_result.scalar_one_or_none() is not None:
            continue

        starts_at = datetime.now() + timedelta(days=days_from_now)

        event = Event(
            title=title,
            description=f"Описание мероприятия: {title}. "
                        f"Приглашаем вас провести время интересно!",
            startsAt=starts_at,
            endsAt=starts_at + timedelta(hours=2),
            price=price,
            ageRating=age_rating,
            city=city,
            status=EventStatus(status),
            hiddenReason=(
                "Мероприятие временно скрыто модератором."
                if status == "hidden"
                else None
            ),
            ownerId=organizer.id,
            venueId=venues[(city, venue_name)].id,
            categories=[categories[category_slug]],
        )

        session.add(event)

    await session.flush()


async def main():
    async with AsyncSessionLocal() as session:
        try:
            await seed_users(session)
            await seed_venues(session)
            await seed_events(session)

            await session.commit()

            print("Events seed completed successfully!")

        except Exception:
            await session.rollback()
            raise


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
    