from datetime import datetime, timedelta
import asyncio
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.message import ConversationMessage
from ..security.auth import require_api_key
from ..services.ai.provider import OllamaProvider
from ..services.ai.summary import SummaryService
from ..services.context import build_assistant_context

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
            answer = await provider.chat(build_assistant_context(db) + "\n\nYou are a private home assistant. Answer the user's question using only the factual context above. Clearly say when the context has no answer; do not invent events, people, or message contents.\n\nUser: " + body.message)
        else:
            answer = "Your local AI model is not configured. I can still show your tasks, notifications, and device status."
    db.add(ConversationMessage(role="assistant", content=answer)); db.commit()
    return {"answer": answer, "model_available": await OllamaProvider().available()}


@router.post("/stream")
async def stream_chat(body: ChatIn, db: Session = Depends(get_db)):
    """Plain text stream for progressive browser rendering."""
    db.add(ConversationMessage(role="user", content=body.message)); db.commit()

    async def type_out(text: str):
        for character in text:
            yield character
            await asyncio.sleep(0.008)

    async def generate():
        answer_parts: list[str] = []
        try:
            if any(word in body.message.lower() for word in ("important", "while i was away", "summarize", "happened")):
                answer = SummaryService().summarize(db, since=datetime.utcnow() - timedelta(days=1))["summary"]
                async for character in type_out(answer):
                    answer_parts.append(character); yield character
            else:
                provider = OllamaProvider()
                if await provider.available():
                    prompt = build_assistant_context(db) + "\n\nYou are a private home assistant. Answer the user's question using only the factual context above. Clearly say when the context has no answer; do not invent events, people, or message contents.\n\nUser: " + body.message
                    async for chunk in provider.chat_stream(prompt):
                        answer_parts.append(chunk); yield chunk
                else:
                    answer = "Your local AI model is not configured. I can still show your tasks, notifications, and device status."
                    async for character in type_out(answer):
                        answer_parts.append(character); yield character
        except Exception:
            answer = "I couldn't generate a response right now. Check that Ollama is running on the Surface."
            async for character in type_out(answer):
                answer_parts.append(character); yield character
        finally:
            db.add(ConversationMessage(role="assistant", content="".join(answer_parts))); db.commit()

    return StreamingResponse(generate(), media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-cache"})
