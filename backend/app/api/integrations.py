from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.integration import Integration
from ..security.auth import require_api_key

router = APIRouter(prefix="/api/integrations", tags=["integrations"], dependencies=[Depends(require_api_key)])
SUPPORTED = {"email", "slack", "discord"}

class IntegrationIn(BaseModel):
    provider: str = Field(pattern="^(email|slack|discord)$")
    enabled: bool = False
    settings: dict = Field(default_factory=dict)

@router.get("")
def list_integrations(db: Session = Depends(get_db)):
    return list(db.scalars(select(Integration)))

@router.put("/{provider}")
def configure(provider: str, body: IntegrationIn, db: Session = Depends(get_db)):
    if provider != body.provider: return {"detail": "Provider must match request path"}
    row = db.scalar(select(Integration).where(Integration.provider == provider))
    if not row:
        row = Integration(provider=provider); db.add(row)
    row.enabled, row.settings = body.enabled, body.settings
    db.commit(); db.refresh(row)
    return row
