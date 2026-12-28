"""
Scoring service.
Handles message validation and reward calculation.
"""
import hashlib
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from core.database import SessionLocal
from core.models.activity import Activity
from core.models.user import User
from core.models.wallet import Wallet
from core.models.wallet_transaction import WalletTransaction

logger = logging.getLogger(__name__)

# Default scoring settings (will be configurable from admin panel later)
DEFAULT_SETTINGS = {
    "min_message_length": 10,
    "min_interval_seconds": 60,
    "max_daily_messages": 50,
    "message_reward": 1,  # Toman
}


def _make_event_id(user_id: int, chat_id: int, message_id: int, activity_type: str) -> str:
    """Create a deterministic unique event id."""
    raw = f"{user_id}:{chat_id}:{message_id}:{activity_type}"
    return hashlib.sha256(raw.encode()).hexdigest()[:64]


def _get_or_create_wallet(db, user_id: int) -> Wallet:
    """Return wallet for user, creating it if missing."""
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if wallet is None:
        wallet = Wallet(user_id=user_id)
        db.add(wallet)
        db.flush()
    return wallet


def is_valid_message(text: str | None, settings: dict | None = None) -> bool:
    """Check if a message is eligible for scoring."""
    if not text:
        return False
    s = settings or DEFAULT_SETTINGS
    if len(text.strip()) < s["min_message_length"]:
        return False
    return True


def award_message_reward(
    telegram_id: int,
    chat_id: int,
    message_id: int,
    text: str,
    settings: dict | None = None,
) -> int:
    """
    Award reward for a valid message.
    Returns the reward amount (0 if not awarded).
    """
    s = settings or DEFAULT_SETTINGS

    if not is_valid_message(text, s):
        return 0

    db = SessionLocal()
    try:
        # Find user
        db_user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if db_user is None:
            logger.warning(f"User {telegram_id} not found for scoring")
            return 0

        internal_user_id = db_user.id
        event_id = _make_event_id(internal_user_id, chat_id, message_id, "message")

        # Idempotency: if event already exists, skip
        existing = db.query(Activity).filter(Activity.event_id == event_id).first()
        if existing is not None:
            return 0

        # Anti-spam: check last message time for this user
        last_activity = (
            db.query(Activity)
            .filter(
                Activity.user_id == internal_user_id,
                Activity.activity_type == "message",
            )
            .order_by(Activity.created_at.desc())
            .first()
        )
        if last_activity is not None:
            elapsed = datetime.now(timezone.utc) - last_activity.created_at
            if elapsed.total_seconds() < s["min_interval_seconds"]:
                logger.debug(f"User {telegram_id} too fast: {elapsed.total_seconds()}s")
                return 0

        reward = int(s["message_reward"])

        # Record activity
        activity = Activity(
            user_id=internal_user_id,
            group_id=chat_id,
            activity_type="message",
            event_id=event_id,
            reward_amount=reward,
            message_id=message_id,
            chat_id=chat_id,
        )
        db.add(activity)

        # Update wallet
        wallet = _get_or_create_wallet(db, internal_user_id)
        wallet.balance_available += reward
        wallet.balance_total_earned += reward

        # Record transaction
        tx = WalletTransaction(
            wallet_id=wallet.id,
            user_id=internal_user_id,
            tx_type="message_reward",
            amount=reward,
            balance_after=wallet.balance_available,
            reason="پاداش پیام معتبر",
            source="group_message",
            event_id=event_id,
            status="completed",
        )
        db.add(tx)

        db.commit()
        logger.info(f"Awarded {reward} Toman to user {telegram_id} for message {message_id}")
        return reward
    except Exception as e:
        db.rollback()
        logger.error(f"Error awarding message reward: {e}")
        return 0
    finally:
        db.close()