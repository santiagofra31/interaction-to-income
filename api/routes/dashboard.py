"""
Dashboard API: overall statistics.
"""
from fastapi import APIRouter
from sqlalchemy import func

from core.database import SessionLocal
from core.models.user import User
from core.models.group import Group
from core.models.wallet import Wallet
from core.models.activity import Activity
from core.models.referral import Referral

router = APIRouter()


@router.get("/stats")
def get_stats():
    """Return overall statistics for the dashboard."""
    db = SessionLocal()
    try:
        total_users = db.query(func.count(User.id)).scalar() or 0
        total_groups = db.query(func.count(Group.id)).scalar() or 0
        active_groups = db.query(func.count(Group.id)).filter(Group.is_active == True).scalar() or 0  # noqa: E712
        total_reward = db.query(func.coalesce(func.sum(Wallet.balance_total_earned), 0)).scalar() or 0
        total_activities = db.query(func.count(Activity.id)).scalar() or 0
        total_referrals = db.query(func.count(Referral.id)).scalar() or 0
        paid_referrals = db.query(func.count(Referral.id)).filter(Referral.reward_paid == True).scalar() or 0  # noqa: E712

        return {
            "total_users": total_users,
            "total_groups": total_groups,
            "active_groups": active_groups,
            "total_reward": int(total_reward),
            "total_activities": total_activities,
            "total_referrals": total_referrals,
            "paid_referrals": paid_referrals,
        }
    finally:
        db.close()