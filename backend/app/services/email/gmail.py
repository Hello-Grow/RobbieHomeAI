import base64
import json
from datetime import datetime
from email.utils import parsedate_to_datetime
from cryptography.fernet import Fernet, InvalidToken
import httpx
from ...config import get_settings

GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
TOKEN_URL = "https://oauth2.googleapis.com/token"
GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"


class GmailService:
    def __init__(self):
        self.settings = get_settings()

    def configured(self) -> bool:
        return bool(self.settings.gmail_client_id and self.settings.gmail_client_secret and self.settings.encryption_key)

    def encrypt(self, value: dict) -> str:
        return Fernet(self.settings.encryption_key.encode()).encrypt(json.dumps(value).encode()).decode()

    def decrypt(self, value: str) -> dict:
        try:
            return json.loads(Fernet(self.settings.encryption_key.encode()).decrypt(value.encode()))
        except (InvalidToken, ValueError) as error:
            raise ValueError("Saved Gmail credentials cannot be decrypted. Check HOME_AI_ENCRYPTION_KEY.") from error

    async def exchange_code(self, code: str) -> dict:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(TOKEN_URL, data={
                "code": code, "client_id": self.settings.gmail_client_id, "client_secret": self.settings.gmail_client_secret,
                "redirect_uri": self.settings.gmail_redirect_uri, "grant_type": "authorization_code",
            })
            response.raise_for_status()
            return response.json()

    async def access_token(self, credential: dict) -> str:
        refresh_token = credential.get("refresh_token")
        if not refresh_token:
            raise ValueError("Gmail did not return a refresh token. Disconnect and connect Gmail again.")
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(TOKEN_URL, data={
                "client_id": self.settings.gmail_client_id, "client_secret": self.settings.gmail_client_secret,
                "refresh_token": refresh_token, "grant_type": "refresh_token",
            })
            response.raise_for_status()
            return response.json()["access_token"]

    async def profile(self, access_token: str) -> dict:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(f"{GMAIL_API}/profile", headers={"Authorization": f"Bearer {access_token}"})
            response.raise_for_status(); return response.json()

    async def recent_messages(self, access_token: str, max_results: int = 20, label_ids: list[str] | None = None) -> list[dict]:
        headers = {"Authorization": f"Bearer {access_token}"}
        params: list[tuple[str, str]] = [("maxResults", str(max_results))]
        for label in label_ids or ["INBOX"]:
            params.append(("labelIds", label))
        async with httpx.AsyncClient(timeout=30) as client:
            listed = await client.get(f"{GMAIL_API}/messages", headers=headers, params=params)
            listed.raise_for_status()
            result = []
            for row in listed.json().get("messages", []):
                response = await client.get(f"{GMAIL_API}/messages/{row['id']}", headers=headers, params=[("format", "metadata"), ("metadataHeaders", "From"), ("metadataHeaders", "Subject"), ("metadataHeaders", "Date")])
                response.raise_for_status(); result.append(response.json())
            return result

    @staticmethod
    def notification_data(message: dict) -> dict:
        headers = {header["name"].lower(): header["value"] for header in message.get("payload", {}).get("headers", [])}
        raw_date = headers.get("date", "")
        try: timestamp = parsedate_to_datetime(raw_date).replace(tzinfo=None)
        except (TypeError, ValueError): timestamp = datetime.utcnow()
        labels = message.get("labelIds", [])
        return {"source": "EMAIL", "source_id": f"gmail:{message['id']}", "sender": headers.get("from", "Unknown sender"), "title": headers.get("subject", "(No subject)"), "body": message.get("snippet", ""), "timestamp": timestamp, "importance": int("IMPORTANT" in labels or "UNREAD" in labels), "url": f"https://mail.google.com/mail/u/0/#all/{message['id']}"}
