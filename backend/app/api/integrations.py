import secrets
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.integration import Integration
from ..models.notification import Notification
from ..security.auth import require_api_key
from ..services.email.gmail import GMAIL_SCOPE, GmailService

router = APIRouter(prefix="/api/integrations", tags=["integrations"], dependencies=[Depends(require_api_key)])
public_router = APIRouter(prefix="/api/integrations", tags=["integrations"])
SUPPORTED = {"email", "slack", "discord"}

class IntegrationIn(BaseModel):
    provider: str = Field(pattern="^(email|slack|discord)$")
    enabled: bool = False
    settings: dict = Field(default_factory=dict)

@router.get("")
def list_integrations(db: Session = Depends(get_db)):
    return [{"provider": item.provider, "enabled": item.enabled, "settings": {key: value for key, value in item.settings.items() if not key.startswith("oauth_")}} for item in db.scalars(select(Integration))]

@router.put("/{provider}")
def configure(provider: str, body: IntegrationIn, db: Session = Depends(get_db)):
    if provider != body.provider: return {"detail": "Provider must match request path"}
    row = db.scalar(select(Integration).where(Integration.provider == provider))
    if not row:
        row = Integration(provider=provider); db.add(row)
    # OAuth credentials are managed only by the OAuth callback, never through this generic endpoint.
    protected = {key: value for key, value in row.settings.items() if key.startswith("oauth_")}
    row.enabled, row.settings = body.enabled, {**protected, **{key: value for key, value in body.settings.items() if not key.startswith("oauth_")}}
    db.commit(); db.refresh(row)
    return {"provider": row.provider, "enabled": row.enabled, "settings": row.settings}


def gmail_row(db: Session) -> Integration:
    row = db.scalar(select(Integration).where(Integration.provider == "email"))
    if not row:
        row = Integration(provider="email", enabled=False, settings={}); db.add(row); db.commit(); db.refresh(row)
    return row


@router.get("/email/gmail/status")
def gmail_status(db: Session = Depends(get_db)):
    row = gmail_row(db); service = GmailService()
    return {"configured": service.configured(), "connected": bool(row.settings.get("oauth_credential")), "email": row.settings.get("connected_email"), "enabled": row.enabled}


@router.get("/email/gmail/connect")
def gmail_connect(db: Session = Depends(get_db)):
    service = GmailService()
    if not service.configured():
        raise HTTPException(400, "Gmail OAuth is not configured. Add the Google client ID, client secret, and encryption key to .env, then restart the server.")
    row = gmail_row(db); state = secrets.token_urlsafe(32); settings = dict(row.settings); settings["oauth_state"] = state; row.settings = settings; db.commit()
    params = {"client_id": service.settings.gmail_client_id, "redirect_uri": service.settings.gmail_redirect_uri, "response_type": "code", "scope": GMAIL_SCOPE, "access_type": "offline", "prompt": "consent", "state": state}
    from urllib.parse import urlencode
    return {"authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)}


@public_router.get("/email/gmail/callback", response_class=HTMLResponse, include_in_schema=False)
async def gmail_callback(code: str | None = Query(default=None), state: str | None = Query(default=None), error: str | None = Query(default=None), db: Session = Depends(get_db)):
    if error: return HTMLResponse(f"<h1>Gmail was not connected</h1><p>Google returned: {error}</p>", status_code=400)
    row = gmail_row(db); expected = row.settings.get("oauth_state")
    if not code or not state or not expected or not secrets.compare_digest(state, expected):
        return HTMLResponse("<h1>Invalid Gmail authorization request</h1><p>Return to Home AI and start the connection again.</p>", status_code=400)
    service = GmailService()
    try:
        credential = await service.exchange_code(code)
        profile = await service.profile(credential["access_token"])
        settings = dict(row.settings); settings.pop("oauth_state", None); settings["oauth_credential"] = service.encrypt({"refresh_token": credential.get("refresh_token")}); settings["connected_email"] = profile.get("emailAddress", "Gmail account"); row.settings = settings; row.enabled = True; db.commit()
    except Exception:
        return HTMLResponse("<h1>Gmail connection failed</h1><p>Check your OAuth client settings and try again.</p>", status_code=400)
    return HTMLResponse("<h1>Gmail connected</h1><p>Return to the Home AI dashboard and choose Sync Gmail.</p>")


@router.post("/email/gmail/sync")
async def gmail_sync(db: Session = Depends(get_db)):
    row = gmail_row(db); encrypted = row.settings.get("oauth_credential")
    if not encrypted: raise HTTPException(400, "Connect Gmail before syncing.")
    try:
        service = GmailService(); token = await service.access_token(service.decrypt(encrypted)); messages = await service.recent_messages(token, label_ids=row.settings.get("allowed_labels") or ["INBOX"])
    except Exception as error:
        raise HTTPException(502, "Gmail sync failed. Reconnect Gmail if access was revoked.") from error
    added = 0
    for message in messages:
        notification = service.notification_data(message)
        if not db.scalar(select(Notification.id).where(Notification.source == notification["source"], Notification.source_id == notification["source_id"])):
            db.add(Notification(**notification)); added += 1
    db.commit()
    return {"ok": True, "messages_seen": len(messages), "notifications_added": added}
