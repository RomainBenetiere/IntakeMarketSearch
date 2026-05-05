"""Estimate ORM model — quantitative market estimates with derivation."""

from __future__ import annotations
from typing import Optional

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Text, Float, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Estimate(Base):
    __tablename__ = "estimates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False)
    metric: Mapped[str] = mapped_column(String(50), nullable=False)  # market_volume, market_value, saturation, penetration, ramp_up
    method: Mapped[str] = mapped_column(String(30), default="derived")  # bottom_up | top_down | derived
    p10: Mapped[float] = mapped_column(Float, nullable=False)
    p50: Mapped[float] = mapped_column(Float, nullable=False)
    p90: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), default="USD")  # USD | units | %
    assumptions: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # list of strings
    derivation: Mapped[str] = mapped_column(Text, default="")
    source_ids: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # list of source IDs
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
