"""
Channels API: list, add, toggle, delete mandatory channels.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.database import SessionLocal
from core.models.mandatory_channel import MandatoryChannel

router = APIRouter()


class ChannelCreate(BaseModel):
    channel_id: int
    username: str | None = None
    title: str | None = None
    invite_link: str | None = None


@router.get("/list")
def list_channels():
    """List all mandatory channels."""
    db = SessionLocal()
    try:
        channels = db.query(MandatoryChannel).order_by(MandatoryChannel.id).all()
        return [
            {
                "id": c.id,
                "channel_id": c.channel_id,
                "username": c.username,
                "title": c.title,
                "invite_link": c.invite_link,
                "is_active": c.is_active,
            }
            for c in channels
        ]
    finally:
        db.close()


@router.post("/add")
def add_channel(ch: ChannelCreate):
    """Add a new mandatory channel."""
    db = SessionLocal()
    try:
        existing = db.query(MandatoryChannel).filter(
            MandatoryChannel.channel_id == ch.channel_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Channel already exists")

        channel = MandatoryChannel(
            channel_id=ch.channel_id,
            username=ch.username,
            title=ch.title,
            invite_link=ch.invite_link,
            is_active=True,
        )
        db.add(channel)
        db.commit()
        db.refresh(channel)
        return {"id": channel.id, "message": "Channel added"}
    finally:
        db.close()


@router.post("/toggle/{channel_id}")
def toggle_channel(channel_id: int):
    """Toggle a channel's active status."""
    db = SessionLocal()
    try:
        ch = db.query(MandatoryChannel).filter(
            MandatoryChannel.channel_id == channel_id
        ).first()
        if not ch:
            raise HTTPException(status_code=404, detail="Channel not found")
        ch.is_active = not ch.is_active
        db.commit()
        return {"channel_id": channel_id, "is_active": ch.is_active}
    finally:
        db.close()


@router.delete("/delete/{channel_id}")
def delete_channel(channel_id: int):
    """Delete a mandatory channel."""
    db = SessionLocal()
    try:
        ch = db.query(MandatoryChannel).filter(
            MandatoryChannel.channel_id == channel_id
        ).first()
        if not ch:
            raise HTTPException(status_code=404, detail="Channel not found")
        db.delete(ch)
        db.commit()
        return {"message": "Channel deleted"}
    finally:
        db.close()