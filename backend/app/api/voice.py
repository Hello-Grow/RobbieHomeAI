from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field
from ..security.auth import require_api_key
from ..services.ai.tts import KokoroTTS

router = APIRouter(prefix="/api/voice", tags=["voice"], dependencies=[Depends(require_api_key)])


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    voice: str = Field(default="af_heart", max_length=32)
    speed: float = Field(default=1.0, ge=0.75, le=1.25)


@router.get("/status")
def voice_status():
    engine = KokoroTTS()
    return {"available": engine.available(), "engine": "kokoro-onnx" if engine.available() else None, "voices": engine.voices}


@router.post("/speak")
async def speak(body: SpeakRequest):
    engine = KokoroTTS()
    if not engine.available():
        raise HTTPException(503, "Local Kokoro voice is not installed. Use the setup script on the Surface.")
    try:
        audio = await run_in_threadpool(engine.synthesize, body.text, body.voice, body.speed)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except Exception as error:
        raise HTTPException(503, "Local voice generation failed.") from error
    return Response(content=audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})
