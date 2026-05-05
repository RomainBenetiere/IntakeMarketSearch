"""Pydantic schemas for Gate endpoints."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class GateAction(BaseModel):
    decision: str  # approved | rejected | edited
    notes: str | None = None
    edited_content: dict | None = None  # Optional replacement payload when decision=edited


class GateDecisionResponse(BaseModel):
    id: str
    project_id: str
    gate: str
    decision: str
    notes: str | None = None
    payload_before: dict | None = None
    payload_after: dict | None = None
    decided_at: datetime

    class Config:
        from_attributes = True
