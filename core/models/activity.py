"""
Activity model.
Records every scoring event (message, like, feedback, etc.).
Each event has a unique event_id to prevent duplicate rewards.
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, String, DateTime, Integer, func, ForeignKey, Index
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    group_id: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True, index=True
    )

    activity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    reward_amount: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    chat_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    meta: Mapped[str | None] = mapped_column(String(512), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_activities_event_id", "event_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<Activity id={self.id} user={self.user_id} type={self.activity_type} reward={self.reward_amount}>"