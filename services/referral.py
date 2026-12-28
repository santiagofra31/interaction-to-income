"""
Referral service.
Handles invite link generation, referral registration, and reward payment.
"""
import logging

from core.database import SessionLocal
from core.models.referral import Referral
from core.models.user import User
from core.models.wallet import Wallet
from core.models.wallet_transaction import WalletTransaction

logger = logging.getLogger(__name__)

DEFAULT_INVITE_REWARD = 10000  # Toman


def get_or_create_wallet(db, user_id: int) -> Wallet:
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if wallet is None:
        wallet = Wallet(user_id=user_id)
        db.add(wallet)
        db.flush()
    return wallet


def register_referral(referrer_telegram_id: int, referred_telegram_id: int) -> bool:
    """
    Register a referral relationship.
    Returns True if newly registered, False if already exists or invalid.
    """
    if referrer_telegram_id == referred_telegram_id:
        return False  # self-referral

    db = SessionLocal()
    try:
        referrer = db.query(User).filter(User.telegram_id == referrer_telegram_id).first()
        referred = db.query(User).filter(User.telegram_id == referred_telegram_id).first()
        if referrer is None or referred is None:
            return False

        # Already has a referrer?
        if referred.referrer_id is not None:
            return False

        # Already registered?
        existing = db.query(Referral).filter(
            Referral.referred_user_id == referred.id
        ).first()
        if existing is not None:
            return False

        referred.referrer_id = referrer_telegram_id
        referral = Referral(
            referrer_user_id=referrer.id,
            referred_user_id=referred.id,
            reward_paid=False,
            reward_amount=DEFAULT_INVITE_REWARD,
        )
        db.add(referral)
        db.commit()
        logger.info(f"Referral registered: {referrer_telegram_id} -> {referred_telegram_id}")
        return True
    except Exception as e:
        db.rollback()
        logger.error(f"Error registering referral: {e}")
        return False
    finally:
        db.close()


def pay_referral_reward(referred_telegram_id: int) -> int:
    """
    Pay the invite reward to the referrer after the referred user completes
    mandatory channel membership.
    Returns reward amount (0 if not paid).
    """
    db = SessionLocal()
    try:
        referred = db.query(User).filter(User.telegram_id == referred_telegram_id).first()
        if referred is None:
            return 0

        referral = db.query(Referral).filter(
            Referral.referred_user_id == referred.id,
            Referral.reward_paid == False,  # noqa: E712
        ).first()
        if referral is None:
            return 0

        reward = referral.reward_amount
        referrer_user_id = referral.referrer_user_id

        wallet = get_or_create_wallet(db, referrer_user_id)
        wallet.balance_available += reward
        wallet.balance_total_earned += reward

        tx = WalletTransaction(
            wallet_id=wallet.id,
            user_id=referrer_user_id,
            tx_type="referral_reward",
            amount=reward,
            balance_after=wallet.balance_available,
            reason="پاداش دعوت موفق",
            source="referral",
            event_id=f"referral:{referral.id}",
            status="completed",
        )
        db.add(tx)

        referral.reward_paid = True
        db.commit()
        logger.info(f"Referral reward paid: {reward} to user {referrer_user_id}")
        return reward
    except Exception as e:
        db.rollback()
        logger.error(f"Error paying referral reward: {e}")
        return 0
    finally:
        db.close()


def get_referral_stats(telegram_id: int) -> dict:
    """Return referral statistics for a user."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if user is None:
            return {"count": 0, "paid_count": 0, "total_earned": 0}

        referrals = db.query(Referral).filter(
            Referral.referrer_user_id == user.id
        ).all()
        paid = [r for r in referrals if r.reward_paid]
        return {
            "count": len(referrals),
            "paid_count": len(paid),
            "total_earned": sum(r.reward_amount for r in paid),
        }
    finally:
        db.close()