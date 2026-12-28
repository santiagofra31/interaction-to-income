"""
Wallet service.
Provides balance and income reports for a user.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from core.database import SessionLocal
from core.models.user import User
from core.models.wallet import Wallet
from core.models.wallet_transaction import WalletTransaction

logger = logging.getLogger(__name__)


def get_or_create_wallet(db, user_id: int) -> Wallet:
    """Return wallet for user, creating it if missing."""
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if wallet is None:
        wallet = Wallet(user_id=user_id)
        db.add(wallet)
        db.flush()
    return wallet


def get_wallet_summary(telegram_id: int) -> dict | None:
    """
    Return a summary of the user's wallet.
    Returns None if user not found.
    """
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if db_user is None:
            return None

        wallet = get_or_create_wallet(db, db_user.id)
        db.commit()
        db.refresh(wallet)

        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start = today_start - timedelta(days=1)
        week_start = today_start - timedelta(days=7)
        month_start = today_start - timedelta(days=30)

        def sum_rewards(since: datetime) -> int:
            result = (
                db.query(func.coalesce(func.sum(WalletTransaction.amount), 0))
                .filter(
                    WalletTransaction.user_id == db_user.id,
                    WalletTransaction.amount > 0,
                    WalletTransaction.created_at >= since,
                )
                .scalar()
            )
            return int(result or 0)

        return {
            "available": wallet.balance_available,
            "pending": wallet.balance_pending,
            "total_earned": wallet.balance_total_earned,
            "total_spent": wallet.balance_total_spent,
            "today": sum_rewards(today_start),
            "yesterday": sum_rewards(yesterday_start) - sum_rewards(today_start),
            "week": sum_rewards(week_start),
            "month": sum_rewards(month_start),
        }
    finally:
        db.close()


def get_recent_transactions(telegram_id: int, limit: int = 10) -> list[dict]:
    """Return recent transactions for a user."""
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if db_user is None:
            return []

        txs = (
            db.query(WalletTransaction)
            .filter(WalletTransaction.user_id == db_user.id)
            .order_by(WalletTransaction.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "type": t.tx_type,
                "amount": t.amount,
                "reason": t.reason or "",
                "created_at": t.created_at,
            }
            for t in txs
        ]
    finally:
        db.close()