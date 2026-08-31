from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.message import ConversationMessage
from ..security.auth import require_api_key
from ..services.ai.provider import OllamaProvider
from ..services.ai.summary import SummaryService

router = APIRouter(prefix="/api/chat", tags=["chat"], dependencies=[Depends(require_api_key)])

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)

@router.post("")
async def chat(body: ChatIn, db: Session = Depends(get_db)):
    db.add(ConversationMessage(role="user", content=body.message)); db.commit()
    normalized = body.message.lower()
    if any(x in normalized for x in ("important", "while i was away", "summarize", "happened")):
        result = SummaryService().summarize(db, since=datetime.utcnow() - timedelta(days=1))
        answer = result["summary"]
    else:
        provider = OllamaProvider()
        if await provider.available():
            answer = await provider.chat("You are a private home assistant. Do not claim facts not supplied. User: " + body.message)
        else:
            answer = "Your local AI model is not configured. I can still show your tasks, notifications, and device status."
    db.add(ConversationMessage(role="assistant", content=answer)); db.commit()
    return {"answer": answer, "model_available": await OllamaProvider().available()}
