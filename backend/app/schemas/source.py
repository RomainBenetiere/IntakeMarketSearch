"""Pydantic schemas for Source endpoints."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class SourceUpdate(BaseModel):
    confidence: str | None = None  # high | medium | low
    trust_status: str | None = None  # pending | validated | excluded
    human_notes: str | None = None


class SourceResponse(BaseModel):
    id: str
    project_id: str
    url: str
    title: str
    snippet: str
    confidence: str
    trust_status: str
    discovered_in: str
    human_notes: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True
