from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import EventStatus
from app.models.associations import event_categories


class Event(Base):
    __tablename__ = "Event"

    __table_args__ = (
        Index("Event_status_startsAt_idx", "status", "startsAt"),
        Index("Event_city_status_idx", "city", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    startsAt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    endsAt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ageRating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    city: Mapped[str | None] = mapped_column(String, nullable=True)

    status: Mapped[EventStatus] = mapped_column(
        Enum(
            EventStatus,
            name="EventStatus",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        default=EventStatus.DRAFT,
        nullable=False,
    )

    hiddenReason: Mapped[str | None] = mapped_column(Text, nullable=True)

    ownerId: Mapped[int] = mapped_column(
        ForeignKey("User.id"),
        nullable=False,
    )

    venueId: Mapped[int | None] = mapped_column(
        ForeignKey("Venue.id", ondelete="SET NULL"),
        nullable=True,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    updatedAt: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    owner: Mapped["User"] = relationship(back_populates="events")
    venue: Mapped["Venue | None"] = relationship(back_populates="events")

    categories: Mapped[list["Category"]] = relationship(
        secondary=event_categories,
        back_populates="events",
    )