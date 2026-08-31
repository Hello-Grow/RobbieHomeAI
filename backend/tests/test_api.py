from fastapi.testclient import TestClient
from app.main import app

HEADERS = {"X-API-Key": "test-key"}

def test_health_and_auth():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/devices").status_code == 401
        assert client.get("/api/devices", headers=HEADERS).status_code == 200

def test_device_registration_and_heartbeat():
    with TestClient(app) as client:
        r = client.post("/api/devices/register", headers=HEADERS, json={"id":"mac-m5","name":"Mac","operating_system":"macOS","capabilities":["open_url"]})
        assert r.status_code == 200
        assert client.post("/api/devices/heartbeat", headers={"X-Device-Token":r.json()["device_token"]}, json={"id":"mac-m5"}).status_code == 200

def test_notification_task_and_briefing():
    with TestClient(app) as client:
        n = client.post("/api/notifications", headers=HEADERS, json={"source":"SYSTEM","source_id":"one","sender":"Home AI","title":"Test","body":"Test message","importance":1})
        assert n.status_code == 200
        assert len(client.get("/api/notifications?important=true", headers=HEADERS).json()) >= 1
        assert client.post("/api/tasks", headers=HEADERS, json={"title":"Study"}).status_code == 200
        assert client.get("/api/briefing/today", headers=HEADERS).status_code == 200
