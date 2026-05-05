import pytest
import pytest_asyncio
from unittest.mock import AsyncMock

from app.models.project import Project
from app.services.state_machine import (
    next_phase,
    is_gate,
    can_advance,
    advance,
    approve_gate,
    reject_gate,
    edit_gate,
    StateMachineError
)

def test_next_phase():
    assert next_phase("INTAKE") == "DOCUMENTS"
    assert next_phase("COMPLETED") is None

def test_is_gate():
    assert is_gate("GATE_PROMPT") is True
    assert is_gate("INTAKE") is False

def test_can_advance():
    assert can_advance("INTAKE", "DOCUMENTS") is True
    assert can_advance("INTAKE", "GATE_PROMPT") is False

@pytest.mark.asyncio
async def test_advance():
    db = AsyncMock()
    project = Project(id="1", current_phase="INTAKE")

    project = await advance(db, project, "DOCUMENTS")
    assert project.current_phase == "DOCUMENTS"

    with pytest.raises(StateMachineError):
        await advance(db, project, "GATE_PROMPT")  # Skips phases

@pytest.mark.asyncio
async def test_approve_gate():
    db = AsyncMock()
    project = Project(id="1", current_phase="GATE_PROMPT")

    project = await approve_gate(db, project)
    assert project.current_phase == "QUICK_RESEARCH"

@pytest.mark.asyncio
async def test_reject_gate():
    db = AsyncMock()
    project = Project(id="1", current_phase="GATE_PROMPT")

    project = await reject_gate(db, project)
    # GATE_PROMPT rolls back to PROMPT_GENERATION
    assert project.current_phase == "PROMPT_GENERATION"
