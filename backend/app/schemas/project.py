"""Pydantic schemas for Project endpoints."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    market: str = Field(..., min_length=1)
    geography: str = Field(..., min_length=1)
    time_horizon: str = Field(..., min_length=1, max_length=100)
    depth: str = Field(default="standard", pattern="^(quick|standard|deep)$")


class ProjectUpdate(BaseModel):
    name: str | None = None
    market: str | None = None
    geography: str | None = None
    time_horizon: str | None = None
    depth: str | None = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    market: str
    geography: str
    time_horizon: str
    depth: str
    current_phase: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    projects: list[ProjectResponse]
    total: int
