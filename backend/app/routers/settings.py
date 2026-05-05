"""Settings router — manage API keys via the UI."""

from __future__ import annotations

from fastapi import APIRouter
from app.config import settings, save_settings, Settings
from app.schemas.report import SettingsRequest, SettingsResponse

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsResponse)
async def get_settings():
    """Check which API keys are configured."""
    s = Settings()
    return SettingsResponse(
        openai_api_key_set=bool(s.openai_api_key),
        perplexity_api_key_set=bool(s.perplexity_api_key),
    )


@router.post("", response_model=SettingsResponse)
async def update_settings(body: SettingsRequest):
    """Save API keys (persisted to data/settings.json)."""
    save_settings(
        openai_key=body.openai_api_key,
        perplexity_key=body.perplexity_api_key,
    )
    # Re-read to confirm
    s = Settings()
    return SettingsResponse(
        openai_api_key_set=bool(s.openai_api_key),
        perplexity_api_key_set=bool(s.perplexity_api_key),
    )
