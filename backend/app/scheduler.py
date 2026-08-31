from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import delete
from .config import get_settings
from .database import SessionLocal
from .models.notification import Notification

scheduler = BackgroundScheduler(timezone="UTC")

def retention_cleanup():
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=get_settings().notification_retention_days)
        db.execute(delete(Notification).where(Notification.created_at < cutoff)); db.commit()
    finally:
        db.close()

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(retention_cleanup, "interval", hours=24, id="notification_retention", replace_existing=True)
        scheduler.start()

