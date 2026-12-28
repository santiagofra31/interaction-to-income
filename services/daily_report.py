"""
Daily report service.
Generates and sends daily reports for registered groups.
"""
import json
import logging
from datetime import datetime, date, timedelta, timezone

from sqlalchemy import func

from core.database import SessionLocal
from core.models.activity import Activity
from core.models.daily_report import DailyReport
from core.models.group import Group
from core.models.reaction import Reaction
from core.models.referral import Referral
from core.models.user import User

logger = logging.getLogger(__name__)

# Tehran timezone (UTC+3:30)
TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))


def get_group_daily_stats(group_id: int, report_date: date) -> dict:
    """
    Compute daily stats for a group.
    Returns dict with: active_users, valid_messages, reactions, total_reward, top_users, referrals
    """
    db = SessionLocal()
    try:
        day_start = datetime(report_date.year, report_date.month, report_date.day, tzinfo=timezone.utc)
        day_end = day_start + timedelta(days=1)

        # Valid messages
        messages = (
            db.query(Activity)
            .filter(
                Activity.chat_id == group_id,
                Activity.activity_type == "message",
                Activity.created_at >= day_start,
                Activity.created_at < day_end,
            )
            .all()
        )
        valid_messages = len(messages)
        total_reward = sum(m.reward_amount for m in messages)
        active_user_ids = set(m.user_id for m in messages)

        # Reactions (rewards given to message authors)
        reactions = (
            db.query(Reaction)
            .filter(
                Reaction.chat_id == group_id,
                Reaction.created_at >= day_start,
                Reaction.created_at < day_end,
            )
            .all()
        )
        reaction_count = len(reactions)
        reaction_reward = sum(r.reward_amount for r in reactions)
        for r in reactions:
            active_user_ids.add(r.author_user_id)

        # Referrals (new users who joined via referral)
        referrals = (
            db.query(Referral)
            .filter(
                Referral.created_at >= day_start,
                Referral.created_at < day_end,
            )
            .all()
        )
        referral_count = len(referrals)

        # Top 5 users by message count + reaction rewards
        user_scores: dict[int, int] = {}
        for m in messages:
            user_scores[m.user_id] = user_scores.get(m.user_id, 0) + m.reward_amount
        for r in reactions:
            user_scores[r.author_user_id] = user_scores.get(r.author_user_id, 0) + r.reward_amount

        top_user_ids = sorted(user_scores.keys(), key=lambda uid: user_scores[uid], reverse=True)[:5]
        top_users = []
        for uid in top_user_ids:
            u = db.query(User).filter(User.id == uid).first()
            if u:
                top_users.append({
                    "name": u.first_name or u.username or f"user_{uid}",
                    "score": user_scores[uid],
                })

        return {
            "active_users": len(active_user_ids),
            "valid_messages": valid_messages,
            "reactions": reaction_count,
            "total_reward": total_reward + reaction_reward,
            "top_users": top_users,
            "referrals": referral_count,
        }
    finally:
        db.close()


def generate_report_text(group_title: str, stats: dict) -> str:
    """Format report as a readable Persian message."""
    top_lines = ""
    for i, u in enumerate(stats["top_users"], 1):
        top_lines += f"{i}. {u['name']} — {u['score']:,} تومان\n"

    return (
        f"📊 <b>گزارش روزانه گروه {group_title}</b>\n\n"
        f"👥 کاربران فعال: <b>{stats['active_users']}</b>\n"
        f"💬 پیام‌های معتبر: <b>{stats['valid_messages']}</b>\n"
        f"👍 واکنش‌ها: <b>{stats['reactions']}</b>\n"
        f"💰 مجموع اعتبار توزیع‌شده: <b>{stats['total_reward']:,}</b> تومان\n"
        f"🔗 دعوت‌های معتبر: <b>{stats['referrals']}</b>\n\n"
        f"🏆 <b>۵ کاربر برتر:</b>\n{top_lines or '—'}"
    )


def save_and_get_report(group_id: int, report_date: date, content: str) -> DailyReport:
    """Save report to DB (idempotent). Returns the report."""
    db = SessionLocal()
    try:
        existing = (
            db.query(DailyReport)
            .filter(
                DailyReport.group_id == group_id,
                DailyReport.report_date == report_date,
            )
            .first()
        )
        if existing:
            return existing

        report = DailyReport(
            group_id=group_id,
            report_date=report_date,
            content=content,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report
    finally:
        db.close()