from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", env_prefix="HOME_AI_", extra="ignore")
    api_key: str = "development-only-change-me"
    database_url: str = "sqlite:///./data/home_ai.db"
    allowed_origins: str = "http://localhost:5173"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    ollama_num_ctx: int = 4096
    ollama_num_predict: int = 220
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_redirect_uri: str = "http://localhost:8000/api/integrations/email/gmail/callback"
    encryption_key: str = ""
    tts_model_dir: Path = Path("./models/kokoro")
    tts_voice: str = "af_heart"
    device_workspace: Path = Path.home() / "HomeAIWorkspace"
    notification_retention_days: int = 30
    heartbeat_seconds: int = 60

    @property
    def origins(self) -> list[str]:
        return [x.strip() for x in self.allowed_origins.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
