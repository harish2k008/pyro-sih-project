import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    NASA_MAP_KEY: Optional[str] = ""
    LIVE_REFRESH_SECONDS: int = 300
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/pyro_db"
    GLOBAL_BOUNDARIES_PATH: str = str(BASE_DIR / "data" / "ne_110m_admin_0_countries.geojson")
    MODEL_PATH: str = str(BASE_DIR / "backend" / "ml" / "pyro_fire_classifier.pkl")
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"
    DEMO_MODE: bool = False

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()
