"""Pydantic schemas for Report endpoints."""

from __future__ import annotations

from pydantic import BaseModel


class ReportResponse(BaseModel):
    project_id: str
    markdown: str
    generated_at: str


class SettingsRequest(BaseModel):
    openai_api_key: str | None = None
    perplexity_api_key: str | None = None


class SettingsResponse(BaseModel):
    openai_api_key_set: bool
    perplexity_api_key_set: bool
