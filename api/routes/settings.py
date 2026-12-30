"""
Settings API: scoring settings (MVP: read-only from defaults).
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/scoring")
def get_scoring_settings():
    """Return current scoring settings (MVP: defaults)."""
    return {
        "message_reward": 1,
        "reaction_reward": 1,
        "invite_reward": 10000,
        "min_message_length": 10,
        "min_interval_seconds": 60,
        "max_daily_messages": 50,
    }