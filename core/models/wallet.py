"""
Wallet model.
One wallet per user. Stores balances in Toman (integer, no decimals).
"""
from datetime import datetime
from sqlalchemy import BigInteger, DateTime, Integer, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Wallet(Base):
    __tablename__ = "wallets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # Balances (all in Toman, integer)
    balance_available: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )
    balance_pending: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )
    balance_total_earned: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )
    balance_total_spent: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Wallet id={self.id} user_id={self.user_id} available={self.balance_available}>"