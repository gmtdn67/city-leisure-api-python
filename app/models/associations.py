from sqlalchemy import Column, ForeignKey, Table

from app.models.base import Base

# Промежуточная таблица (Мероприятие - многие ко многим - Категория)

event_categories = Table(
    "event_categories",
    Base.metadata,
    Column(
        "event_id",
        ForeignKey("Event.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "category_id",
        ForeignKey("Category.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)