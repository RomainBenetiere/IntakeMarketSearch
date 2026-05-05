"""GateDecision ORM model — audit log for every human approval gate."""

from __future__ import annotations
from typing import Optional

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class GateDecision(Base):
    __tablename__ = "gate_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False)
    gate: Mapped[str] = mapped_column(String(30), nullable=False)  # GATE_PROMPT | GATE_SOURCES | GATE_CALCULATIONS | GATE_REPORT
    decision: Mapped[str] = mapped_column(String(20), nullable=False)  # approved | rejected | edited
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payload_before: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    payload_after: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
