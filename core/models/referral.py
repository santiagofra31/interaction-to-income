"""
Referral model.
Records who invited whom, and the reward status.
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, String, DateTime, Integer, func, ForeignKey, Boolean
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    referrer_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    referred_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    reward_paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reward_amount: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Referral referrer={self.referrer_user_id} referred={self.referred_user_id} paid={self.reward_paid}>"