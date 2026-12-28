"""
Core configuration module.
Reads settings from .env file.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Application settings loaded from environment variables."""

    # Telegram Bot
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    BOT_USERNAME: str = os.getenv("BOT_USERNAME", "")

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://ii_app:IiApp_2026_Strong!@localhost:5432/interaction_to_income",
    )

    # Admin
    ADMIN_TELEGRAM_ID: int = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))

    # App
    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_TIMEZONE: str = os.getenv("APP_TIMEZONE", "Asia/Tehran")

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev_secret_key_change_later")


# Singleton instance
settings = Settings()