"""
Reaction model.
Records each reaction event to prevent duplicate rewards.
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, String, DateTime, Integer, func, ForeignKey, Index
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Reaction(Base):
    __tablename__ = "reactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    reactor_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)

    reaction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    reward_amount: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    event_id: Mapped[str] = mapped_column(String(128), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_reactions_event_id", "event_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<Reaction id={self.id} reactor={self.reactor_user_id} author={self.author_user_id} type={self.reaction_type}>"