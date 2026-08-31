from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.device import Device
from ..security.auth import hash_token, new_device_token, require_api_key, verify_token

router = APIRouter(prefix="/api/devices", tags=["devices"])

class RegisterRequest(BaseModel):
    id: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=100)
    operating_system: str = Field(min_length=1, max_length=80)
    capabilities: list[str] = Field(default_factory=list, max_length=30)
    agent_version: str = Field(default="1.0", max_length=30)

class HeartbeatRequest(BaseModel):
    id: str

@router.post("/register", dependencies=[Depends(require_api_key)])
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.get(Device, body.id)
    token = new_device_token()
    if existing:
        existing.name, existing.operating_system, existing.capabilities = body.name, body.operating_system, body.capabilities
        existing.agent_version, existing.token_hash, existing.last_seen = body.agent_version, hash_token(token), datetime.utcnow()
    else:
        db.add(Device(id=body.id, name=body.name, operating_system=body.operating_system, capabilities=body.capabilities, agent_version=body.agent_version, token_hash=hash_token(token)))
    db.commit()
    return {"device_token": token, "heartbeat_seconds": 60}

@router.post("/heartbeat")
def heartbeat(body: HeartbeatRequest, x_device_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    device = db.get(Device, body.id)
    if not device or not x_device_token or not verify_token(x_device_token, device.token_hash):
        raise HTTPException(401, "Invalid device token")
    device.last_seen = datetime.utcnow(); db.commit()
    return {"ok": True}

@router.get("", dependencies=[Depends(require_api_key)])
def list_devices(db: Session = Depends(get_db)):
    return list(db.scalars(select(Device).order_by(Device.name)))
