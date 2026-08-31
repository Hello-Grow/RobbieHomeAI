import os
os.environ["HOME_AI_DATABASE_URL"] = "sqlite:///./test_home_ai.db"
os.environ["HOME_AI_API_KEY"] = "test-key"
from fastapi.testclient import TestClient
from app.main import app

def pytest_sessionfinish(session, exitstatus):
    try: os.remove("test_home_ai.db")
    except FileNotFoundError: pass

def client():
    return TestClient(app)
