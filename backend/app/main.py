from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .config import get_settings
from .database import Base, engine
from . import models  # ensure models are registered before create_all
from .scheduler import scheduler, start_scheduler
from .api import auth, briefing, chat, data, devices, integrations, notifications, tasks, voice
from .services.ai.provider import OllamaProvider

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    start_scheduler()
    yield
    if scheduler.running: scheduler.shutdown(wait=False)

app = FastAPI(title="Home AI", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().origins, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
for router in (auth.router, briefing.router, chat.router, data.router, devices.router, integrations.router, integrations.public_router, notifications.router, tasks.router, voice.router):
    app.include_router(router)

@app.get("/api/health")
async def health():
    return {"server": "online", "ai_online": await OllamaProvider().available()}

@app.websocket("/ws/status")
async def status_socket(socket: WebSocket):
    await socket.accept()
    try:
        while True:
            await socket.send_json({"type": "status", "server": "online", "ai_online": await OllamaProvider().available()})
            await socket.receive_text()
    except WebSocketDisconnect:
        pass
