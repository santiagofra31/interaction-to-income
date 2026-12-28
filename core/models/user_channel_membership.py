"""
UserChannelMembership model.
Tracks each user's membership status in mandatory channels.
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, DateTime, Integer, func, ForeignKey, Boolean, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class UserChannelMembership(Base):
    __tablename__ = "user_channel_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("mandatory_channels.channel_id", ondelete="CASCADE"),
        nullable=False, index=True
    )

    is_member: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("user_id", "channel_id", name="uq_user_channel"),
    )

    def __repr__(self) -> str:
        return f"<UserChannelMembership user={self.user_id} channel={self.channel_id} member={self.is_member}>"