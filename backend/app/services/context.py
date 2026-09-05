"""Build a bounded, factual context window for the local assistant."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..models.device import Device
from ..models.message import ConversationMessage
from ..models.notification import Notification
from ..models.task import Task


def build_assistant_context(db: Session) -> str:
    notifications = list(db.scalars(select(Notification).order_by(Notification.timestamp.desc()).limit(30)))
    tasks = list(db.scalars(select(Task).where(Task.completed.is_(False)).order_by(Task.due_at).limit(20)))
    devices = list(db.scalars(select(Device).order_by(Device.name)))
    recent_conversation = list(reversed(list(db.scalars(select(ConversationMessage).order_by(ConversationMessage.created_at.desc()).limit(12)))))
    notification_lines = [
        f"- [{item.source}] {'IMPORTANT ' if item.importance else ''}{'UNREAD ' if not item.read else ''}from {item.sender}: {item.title}. Preview: {item.body[:280]}"
        for item in notifications
    ] or ["- No synced notifications."]
    task_lines = [f"- {task.title}" + (f" (due {task.due_at.isoformat()})" if task.due_at else "") for task in tasks] or ["- No open tasks."]
    device_lines = [f"- {device.name}: {device.operating_system}, last seen {device.last_seen.isoformat()}" for device in devices] or ["- No registered devices."]
    conversation_lines = [f"- {message.role}: {message.content[:600]}" for message in recent_conversation] or ["- No previous conversation."]
    return "\n".join(["FACTUAL HOME AI CONTEXT", "Notifications:", *notification_lines, "Open tasks:", *task_lines, "Devices:", *device_lines, "Recent conversation:", *conversation_lines])
