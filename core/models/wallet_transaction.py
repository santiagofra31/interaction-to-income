"""
WalletTransaction model.
Immutable ledger of all financial movements.
NEVER delete or modify rows. Use corrective transactions instead.
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, String, DateTime, Integer, func, ForeignKey, Index
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    wallet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wallets.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Transaction details
    tx_type: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_after: Mapped[int] = mapped_column(BigInteger, nullable=False)

    reason: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="completed", nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_wallet_tx_event_id", "event_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<WalletTransaction id={self.id} user_id={self.user_id} type={self.tx_type} amount={self.amount}>"