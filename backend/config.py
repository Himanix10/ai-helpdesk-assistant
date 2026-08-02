import os
from dataclasses import dataclass

@dataclass
class Settings:
    PROJECT_NAME: str = "AI Helpdesk Ticket Assistant"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./database/helpdesk.db")
    MODEL_NAME: str = os.getenv("MODEL_NAME", "all-MiniLM-L6-v2")
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.75"))
    ADMIN_SECRET_KEY: str = os.getenv("ADMIN_SECRET_KEY", "admin123")
    USE_TFIDF_ENGINE: bool = os.getenv("USE_TFIDF_ENGINE", "false").lower() in ("true", "1", "yes")

settings = Settings()
