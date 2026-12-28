"""
Reaction scoring service.
Handles reaction events: validate, prevent duplicates, award to message author.
No messages are sent to the group.
"""
import hashlib
import logging

from sqlalchemy import func

from core.database import SessionLocal
from core.models.activity import Activity
from core.models.reaction import Reaction
from core.models.user import User
from core.models.wallet import Wallet
from core.models.wallet_transaction import WalletTransaction

logger = logging.getLogger(__name__)

# Positive reaction types (Telegram standard emoji)
POSITIVE_REACTIONS = {
    "👍", "❤️", "🔥", "🥰", "👏", "😁", "🤩", "🤝", "🎉", "💯",
    "😍", "🥳", "😎", "🤗", "🙏", "👌", "💪", "✨", "🌟", "⭐",
}

# Default reaction reward (Toman)
DEFAULT_REACTION_REWARD = 1


def _make_event_id(chat_id: int, message_id: int, reactor_user_id: int, reaction_type: str) -> str:
    """Deterministic unique event id."""
    raw = f"{chat_id}:{message_id}:{reactor_user_id}:{reaction_type}"
    return hashlib.sha256(raw.encode()).hexdigest()[:64]


def _get_or_create_wallet(db, user_id: int) -> Wallet:
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if wallet is None:
        wallet = Wallet(user_id=user_id)
        db.add(wallet)
        db.flush()
    return wallet


def process_reaction(
    chat_id: int,
    message_id: int,
    reactor_telegram_id: int,
    reaction_type: str,
) -> int:
    """
    Process a reaction event.
    - Find the author of the original message via activities table
    - Skip if reactor == author (self-reaction)
    - Skip if reaction is not positive
    - Skip if already processed (event_id exists)
    - Award reward to author's wallet
    Returns reward amount (0 if not awarded).
    """
    if reaction_type not in POSITIVE_REACTIONS:
        return 0

    db = SessionLocal()
    try:
        # Find reactor (internal user)
        reactor = db.query(User).filter(User.telegram_id == reactor_telegram_id).first()
        if reactor is None:
            logger.warning(f"Reactor {reactor_telegram_id} not found")
            return 0

        # Find original message author via activities table
        original_activity = (
            db.query(Activity)
            .filter(
                Activity.chat_id == chat_id,
                Activity.message_id == message_id,
                Activity.activity_type == "message",
            )
            .first()
        )
        if original_activity is None:
            logger.debug(f"Original message not found in activities: chat={chat_id} msg={message_id}")
            return 0

        author_user_id = original_activity.user_id

        # Prevent self-reaction
        if reactor.id == author_user_id:
            logger.debug(f"Self-reaction skipped: user={reactor.id}")
            return 0

        event_id = _make_event_id(chat_id, message_id, reactor.id, reaction_type)

        # Idempotency: already processed
        existing = db.query(Reaction).filter(Reaction.event_id == event_id).first()
        if existing is not None:
            return 0

        reward = DEFAULT_REACTION_REWARD

        # Record reaction
        reaction = Reaction(
            reactor_user_id=reactor.id,
            author_user_id=author_user_id,
            chat_id=chat_id,
            message_id=message_id,
            reaction_type=reaction_type,
            reward_amount=reward,
            event_id=event_id,
        )
        db.add(reaction)

        # Update author's wallet
        wallet = _get_or_create_wallet(db, author_user_id)
        wallet.balance_available += reward
        wallet.balance_total_earned += reward

        # Record transaction
        tx = WalletTransaction(
            wallet_id=wallet.id,
            user_id=author_user_id,
            tx_type="reaction_reward",
            amount=reward,
            balance_after=wallet.balance_available,
            reason=f"پاداش واکنش {reaction_type}",
            source="message_reaction",
            event_id=event_id,
            status="completed",
        )
        db.add(tx)

        db.commit()
        logger.info(
            f"Reaction reward: author={author_user_id} reactor={reactor.id} "
            f"msg={message_id} type={reaction_type} +{reward}"
        )
        return reward
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing reaction: {e}")
        return 0
    finally:
        db.close()