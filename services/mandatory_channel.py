"""
Mandatory channel service.
Handles checking whether a user is a member of required Telegram channels.
"""
import logging
from sqlalchemy import func

from telegram import Bot
from telegram.error import TelegramError

from core.database import SessionLocal
from core.models.mandatory_channel import MandatoryChannel
from core.models.user import User
from core.models.user_channel_membership import UserChannelMembership

logger = logging.getLogger(__name__)


async def check_user_membership(
    bot: Bot,
    telegram_id: int,
    channel_id: int,
) -> bool:
    """
    Check if a user is a member of a specific channel using getChatMember.
    Returns True if member, False otherwise.
    """
    try:
        member = await bot.get_chat_member(chat_id=channel_id, user_id=telegram_id)
        status = member.status
        is_member = status in ("member", "administrator", "creator")
        logger.debug(
            f"getChatMember user={telegram_id} channel={channel_id} status={status} -> {is_member}"
        )
        return is_member
    except TelegramError as e:
        logger.warning(
            f"getChatMember failed for user={telegram_id} channel={channel_id}: {e}"
        )
        return False


async def get_missing_channels(
    bot: Bot,
    telegram_id: int,
) -> list[MandatoryChannel]:
    """
    Return list of active mandatory channels that the user is NOT a member of.
    """
    db = SessionLocal()
    try:
        # Find internal user id
        db_user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if db_user is None:
            logger.warning(f"User with telegram_id={telegram_id} not found in DB")
            return []

        internal_user_id = db_user.id

        channels = (
            db.query(MandatoryChannel)
            .filter(MandatoryChannel.is_active == True)  # noqa: E712
            .all()
        )

        missing = []
        for ch in channels:
            is_member = await check_user_membership(bot, telegram_id, ch.channel_id)

            membership = (
                db.query(UserChannelMembership)
                .filter(
                    UserChannelMembership.user_id == internal_user_id,
                    UserChannelMembership.channel_id == ch.channel_id,
                )
                .first()
            )
            if membership is None:
                membership = UserChannelMembership(
                    user_id=internal_user_id,
                    channel_id=ch.channel_id,
                    is_member=is_member,
                )
                db.add(membership)
            else:
                membership.is_member = is_member
            membership.last_checked_at = func.now()

            if not is_member:
                missing.append(ch)

        db.commit()
        return missing
    finally:
        db.close()


def get_active_channels() -> list[MandatoryChannel]:
    """Return all active mandatory channels."""
    db = SessionLocal()
    try:
        return (
            db.query(MandatoryChannel)
            .filter(MandatoryChannel.is_active == True)  # noqa: E712
            .all()
        )
    finally:
        db.close()