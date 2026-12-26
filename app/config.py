"""Application settings and canonical platform metadata for Multi-Social Video Studio."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Environment-driven settings; never hardcodes credentials."""

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    connector_mode: str = "sandbox"  # sandbox | postiz | webhook
    studio_host: str = "127.0.0.1"
    studio_port: int = 8765

    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"

    postiz_url: str = "http://127.0.0.1:4007"
    postiz_api_key: str = ""

    publish_webhook_url: str = ""
    publish_webhook_token: str = ""

    @property
    def data_dir(self) -> Path:
        return REPO_ROOT / "data"

    @property
    def uploads_dir(self) -> Path:
        return REPO_ROOT / "uploads"

    @property
    def exports_dir(self) -> Path:
        return REPO_ROOT / "exports"

    @property
    def dist_dir(self) -> Path:
        return REPO_ROOT / "dist"

    @property
    def skills_dir(self) -> Path:
        return REPO_ROOT / "skills"

    @property
    def static_dir(self) -> Path:
        return REPO_ROOT / "static"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "studio.db"


PLATFORM_SPECS: dict[str, dict] = {
    "youtube": {
        "label": "YouTube (16:9 Long)",
        "category": "Long Video",
        "default_ratio": "16:9",
        "max_chars": 5000,
        "title_limit": 100,
        "postiz_type": "youtube",
    },
    "youtube_shorts": {
        "label": "YouTube Shorts",
        "category": "Vertical Short",
        "default_ratio": "9:16",
        "max_chars": 1000,
        "title_limit": 100,
        "postiz_type": "youtube",
    },
    "instagram_reels": {
        "label": "Instagram Reels",
        "category": "Vertical Short",
        "default_ratio": "9:16",
        "max_chars": 2200,
        "title_limit": 0,
        "postiz_type": "instagram",
    },
    "tiktok": {
        "label": "TikTok",
        "category": "Vertical Short",
        "default_ratio": "9:16",
        "max_chars": 2200,
        "title_limit": 0,
        "postiz_type": "tiktok",
    },
    "facebook": {
        "label": "Facebook Page / Reels",
        "category": "Social Video",
        "default_ratio": "9:16",
        "max_chars": 5000,
        "title_limit": 80,
        "postiz_type": "facebook",
    },
    "linkedin": {
        "label": "LinkedIn Video",
        "category": "Professional Feed",
        "default_ratio": "1:1",
        "max_chars": 3000,
        "title_limit": 0,
        "postiz_type": "linkedin",
    },
    "x": {
        "label": "X (Twitter) Clip",
        "category": "Micro-Video",
        "default_ratio": "16:9",
        "max_chars": 280,
        "title_limit": 0,
        "postiz_type": "x",
    },
}

settings = Settings()
