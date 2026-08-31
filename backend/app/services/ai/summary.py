from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from ...models.notification import Notification


class SummaryService:
    """Fact-only fallback summary; a configured local model may later refine prose."""
    def summarize(self, db: Session, source: str | None = None, since: datetime | None = None) -> dict:
        query = select(Notification).order_by(Notification.timestamp.desc())
        if source:
            query = query.where(Notification.source == source.upper())
        if since:
            query = query.where(Notification.timestamp >= since)
        items = list(db.scalars(query.limit(50)))
        important = [self._item(n) for n in items if n.importance > 0]
        headlines = "; ".join(f"{item.source}: {item.title}" for item in items[:5])
        return {
            "summary": f"FACT: {len(items)} matching notifications, including {len(important)} marked important." + (f" Recent items: {headlines}." if headlines else ""),
            "important_items": important,
            "action_items": [],
            "questions": [],
            "sources": sorted({n.source for n in items}),
            "certainty": "FACT",
        }

    @staticmethod
    def _item(n: Notification) -> dict:
        return {"source": n.source, "sender": n.sender, "title": n.title, "timestamp": n.timestamp.isoformat(), "url": n.url}
