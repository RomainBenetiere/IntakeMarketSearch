"""Pydantic schemas for Estimate endpoints."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class EstimateResponse(BaseModel):
    id: str
    project_id: str
    metric: str
    method: str
    p10: float
    p50: float
    p90: float
    unit: str
    assumptions: list[str] | None = None
    derivation: str
    source_ids: list[str] | None = None
    created_at: datetime

    class Config:
        from_attributes = True
