from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.notification import Notification
from ..security.auth import require_api_key

router = APIRouter(prefix="/api/notifications", tags=["notifications"], dependencies=[Depends(require_api_key)])

class NotificationIn(BaseModel):
    source: str = Field(pattern="^(EMAIL|SLACK|DISCORD|SYSTEM)$")
    source_id: str = Field(min_length=1, max_length=255)
    sender: str = Field(max_length=255)
    title: str = Field(max_length=500)
    body: str = Field(max_length=20000)
    importance: int = Field(default=0, ge=0, le=2)
    url: str | None = Field(default=None, max_length=2000)

@router.get("")
def list_notifications(source: str | None = None, unread: bool = False, important: bool = False, db: Session = Depends(get_db)):
    q = select(Notification).order_by(Notification.timestamp.desc())
    if source: q = q.where(Notification.source == source.upper())
    if unread: q = q.where(Notification.read.is_(False))
    if important: q = q.where(Notification.importance > 0)
    return list(db.scalars(q.limit(200)))

@router.post("")
def add_notification(body: NotificationIn, db: Session = Depends(get_db)):
    n = Notification(**body.model_dump()); db.add(n); db.commit(); db.refresh(n); return n

@router.post("/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db)):
    n = db.get(Notification, notification_id)
    if not n: raise HTTPException(404, "Notification not found")
    n.read = True; db.commit(); return {"ok": True}
