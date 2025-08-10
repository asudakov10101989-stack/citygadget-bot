
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BOT_TOKEN: str
    FORWARD_CHAT_ID: str | None = None   # chat/user ID to forward leads
    ADMIN_IDS: str | None = None         # comma-separated admin IDs

settings = Settings()
