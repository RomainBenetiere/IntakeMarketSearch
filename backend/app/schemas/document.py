"""Pydantic schemas for Document endpoints."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    file_type: str
    summary: str | None = None
    extracted_facts: list[str] | None = None
    uploaded_at: datetime

    class Config:
        from_attributes = True
