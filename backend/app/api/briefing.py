from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.device import Device
from ..models.notification import Notification
from ..models.task import Task
from ..security.auth import require_api_key
from ..services.ai.provider import OllamaProvider

router = APIRouter(prefix="/api/briefing", tags=["briefing"], dependencies=[Depends(require_api_key)])

@router.get("/today")
async def today(db: Session = Depends(get_db)):
    since = datetime.utcnow() - timedelta(days=1)
    important = db.scalar(select(func.count()).select_from(Notification).where(Notification.timestamp >= since, Notification.importance > 0)) or 0
    tasks = list(db.scalars(select(Task).where(Task.completed.is_(False)).order_by(Task.due_at).limit(10)))
    devices = list(db.scalars(select(Device)))
    return {"prose": f"Good morning. FACT: {important} important items and {len(tasks)} open tasks.", "important_count": important, "tasks": tasks, "devices": devices, "ai_online": await OllamaProvider().available()}
