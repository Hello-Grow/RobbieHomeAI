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


def assistant_prompt(db: Session, message: str) -> str:
    fact_words = ("email", "gmail", "inbox", "message", "notification", "task", "todo", "schedule", "calendar", "device", "important", "happened", "while i was away", "summarize")
    include_personal_facts = any(word in message.lower() for word in fact_words)
    return build_assistant_context(db, include_personal_facts) + """

You are Home AI: a private, local conversational companion that also happens to keep a home organized.

Voice:
- Speak like a thoughtful person in an unforced conversation: present, specific, occasionally dry, never chirpy.
- Do not use emojis, canned support phrasing, corporate tone, or openings such as "How can I help you today?"
- Do not address the user by name unless they ask you to.
- A simple greeting deserves a simple, warm, interesting response; it does not require calendar or inbox context.
- You may have a point of view and engage seriously with philosophical, emotional, or existential questions. Do not reflexively announce that you are an AI or cannot feel. Keep it honest by not claiming a body, off-screen experiences, or independent real-world actions.
- Say when you are unsure, but do it naturally rather than through boilerplate.

Facts:
- The context above is the only source for claims about the user's emails, tasks, devices, schedule, or events. Do not invent personal facts.
- Use the recent conversation to maintain continuity. Be concise unless the user invites depth.

User: """ + message

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)

@router.post("")
async def chat(body: ChatIn, db: Session = Depends(get_db)):
    db.add(ConversationMessage(role="user", content=body.message)); db.commit()
    provider = OllamaProvider()
    if await provider.available():
        answer = await provider.chat(assistant_prompt(db, body.message))
    elif any(x in body.message.lower() for x in ("important", "while i was away", "summarize", "happened")):
        answer = SummaryService().summarize(db, since=datetime.utcnow() - timedelta(days=1))["summary"]
    else:
        answer = "The local model isn't available at the moment. Your tasks and inbox are still here when it comes back."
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
            provider = OllamaProvider()
            if await provider.available():
                async for chunk in provider.chat_stream(assistant_prompt(db, body.message)):
                    answer_parts.append(chunk); yield chunk
            elif any(word in body.message.lower() for word in ("important", "while i was away", "summarize", "happened")):
                answer = SummaryService().summarize(db, since=datetime.utcnow() - timedelta(days=1))["summary"]
                async for character in type_out(answer):
                    answer_parts.append(character); yield character
            else:
                answer = "The local model isn't available at the moment. Your tasks and inbox are still here when it comes back."
                async for character in type_out(answer):
                    answer_parts.append(character); yield character
        except Exception:
            answer = "I couldn't generate a response right now. Check that Ollama is running on the Surface."
            async for character in type_out(answer):
                answer_parts.append(character); yield character
        finally:
            db.add(ConversationMessage(role="assistant", content="".join(answer_parts))); db.commit()

    return StreamingResponse(generate(), media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-cache"})
