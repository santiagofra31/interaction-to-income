"""
DailyReport model.
Stores daily report data for each group to prevent duplicate sends.
"""
from datetime import datetime, date
from sqlalchemy import (
    BigInteger, String, DateTime, Date, Integer, func, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    group_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True
    )
    report_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Report content (JSON)
    content: Mapped[str] = mapped_column(String(4096), nullable=False)

    # Delivery status
    sent_to_group: Mapped[bool] = mapped_column(default=False, nullable=False)
    sent_to_admin: Mapped[bool] = mapped_column(default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("group_id", "report_date", name="uq_group_report_date"),
    )

    def __repr__(self) -> str:
        return f"<DailyReport group={self.group_id} date={self.report_date}>"