from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import Role


class User(Base):
    __tablename__ = "User"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    passwdHash: Mapped[str] = mapped_column(String, nullable=False)
    refreshTokenHash: Mapped[str | None] = mapped_column(String, nullable=True)

    role: Mapped[Role] = mapped_column(
        Enum(
            Role,
            name="Role",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        default=Role.ORGANIZER,
        nullable=False,
    )

    createdAt: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    events: Mapped[list["Event"]] = relationship(back_populates="owner")