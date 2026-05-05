"""Application configuration — loads from .env or runtime settings."""

from __future__ import annotations

import json
import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Persistent config file for API keys set via the UI
_SETTINGS_FILE = Path(__file__).resolve().parent.parent / "data" / "settings.json"


def _load_persisted() -> dict:
    """Load API keys that were saved via the Settings UI."""
    if _SETTINGS_FILE.exists():
        try:
            return json.loads(_SETTINGS_FILE.read_text())
        except Exception:
            return {}
    return {}


class Settings(BaseSettings):
    # --- API keys (env takes precedence, then persisted settings) ---
    openai_api_key: str = ""
    perplexity_api_key: str = ""

    # --- Database ---
    database_url: str = "sqlite+aiosqlite:///./data/intakemarket.db"

    # --- File paths ---
    upload_dir: str = "./data/uploads"
    report_dir: str = "./data/reports"

    # --- OpenAI ---
    openai_model: str = "gpt-4o"
    openai_model_advanced: str = "gpt-5.5"
    openai_model_o3: str = "o3"
    openai_model_codex: str = "gpt-4o"

    # --- Perplexity ---
    perplexity_model_quick: str = "sonar"
    perplexity_model_deep: str = "sonar-deep-research"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def model_post_init(self, __context):
        """Merge persisted settings for any keys not set via env."""
        persisted = _load_persisted()
        if not self.openai_api_key and persisted.get("openai_api_key"):
            self.openai_api_key = persisted["openai_api_key"]
        if not self.perplexity_api_key and persisted.get("perplexity_api_key"):
            self.perplexity_api_key = persisted["perplexity_api_key"]


def save_settings(openai_key: str | None = None, perplexity_key: str | None = None):
    """Persist API keys set via the Settings UI."""
    _SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    current = _load_persisted()
    if openai_key is not None:
        current["openai_api_key"] = openai_key
    if perplexity_key is not None:
        current["perplexity_api_key"] = perplexity_key
    _SETTINGS_FILE.write_text(json.dumps(current, indent=2))


settings = Settings()
