"""State machine — enforces strict phase progression and gate logic.

This is the orchestration core. No phase can be skipped, no gate can be
silently bypassed.
"""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.gate_decision import GateDecision
from app.models.phase_artifact import PhaseArtifact

# ── Ordered phase list ───────────────────────────────────────────────
PHASE_ORDER = [
    "INTAKE",
    "DOCUMENTS",
    "SCOPE_REFINEMENT",
    "PROMPT_GENERATION",
    "GATE_PROMPT",
    "QUICK_RESEARCH",
    "GATE_SOURCES",
    "DEEP_RESEARCH",
    "TRIANGULATION",
    "GATE_CALCULATIONS",
    "REPORT_GENERATION",
    "GATE_REPORT",
    "COMPLETED",
]

GATE_PHASES = {"GATE_PROMPT", "GATE_SOURCES", "GATE_CALCULATIONS", "GATE_REPORT"}

# Mapping: gate → the producing phase it rolls back to on rejection
GATE_ROLLBACK = {
    "GATE_PROMPT": "PROMPT_GENERATION",
    "GATE_SOURCES": "QUICK_RESEARCH",
    "GATE_CALCULATIONS": "TRIANGULATION",
    "GATE_REPORT": "REPORT_GENERATION",
}

# Human-readable labels for the UI
PHASE_LABELS = {
    "INTAKE": "Intake",
    "DOCUMENTS": "Document Ingestion",
    "SCOPE_REFINEMENT": "Scope Refinement",
    "PROMPT_GENERATION": "Prompt Generation",
    "GATE_PROMPT": "🚧 Approve Prompt",
    "QUICK_RESEARCH": "Quick Research",
    "GATE_SOURCES": "🚧 Validate Sources",
    "DEEP_RESEARCH": "Deep Research",
    "TRIANGULATION": "Triangulation",
    "GATE_CALCULATIONS": "🚧 Approve Calculations",
    "REPORT_GENERATION": "Report Generation",
    "GATE_REPORT": "🚧 Approve Report",
    "COMPLETED": "✅ Completed",
}


class StateMachineError(Exception):
    """Raised when a phase transition is invalid."""
    pass


def _phase_index(phase: str) -> int:
    try:
        return PHASE_ORDER.index(phase)
    except ValueError:
        raise StateMachineError(f"Unknown phase: {phase}")


def next_phase(current: str) -> str | None:
    """Return the next phase in sequence, or None if at COMPLETED."""
    idx = _phase_index(current)
    if idx + 1 < len(PHASE_ORDER):
        return PHASE_ORDER[idx + 1]
    return None


def is_gate(phase: str) -> bool:
    return phase in GATE_PHASES


def can_advance(current_phase: str, target_phase: str) -> bool:
    """Check if advancing from current to target is valid."""
    expected = next_phase(current_phase)
    return expected == target_phase


async def advance(db: AsyncSession, project: Project, target_phase: str) -> Project:
    """
    Move project to target_phase if valid, else raise.
    Gate phases can only be reached via advance(); they are cleared via
    approve_gate() or reject_gate().
    """
    if not can_advance(project.current_phase, target_phase):
        expected = next_phase(project.current_phase)
        raise StateMachineError(
            f"Cannot advance from {project.current_phase} to {target_phase}. "
            f"Expected next phase: {expected}"
        )

    project.current_phase = target_phase
    project.updated_at = datetime.now(timezone.utc)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def approve_gate(
    db: AsyncSession,
    project: Project,
    notes: str | None = None,
    payload_before: dict | None = None,
    payload_after: dict | None = None,
) -> Project:
    """Approve the current gate and advance to the next phase."""
    if not is_gate(project.current_phase):
        raise StateMachineError(f"{project.current_phase} is not a gate phase.")

    # Log the decision
    decision = GateDecision(
        project_id=project.id,
        gate=project.current_phase,
        decision="approved",
        notes=notes,
        payload_before=payload_before,
        payload_after=payload_after,
        decided_at=datetime.now(timezone.utc),
    )
    db.add(decision)

    # Advance
    nxt = next_phase(project.current_phase)
    if nxt is None:
        raise StateMachineError("No phase after current gate.")
    project.current_phase = nxt
    project.updated_at = datetime.now(timezone.utc)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def reject_gate(
    db: AsyncSession,
    project: Project,
    notes: str | None = None,
    payload_before: dict | None = None,
) -> Project:
    """Reject the current gate — rolls back to the producing phase."""
    if not is_gate(project.current_phase):
        raise StateMachineError(f"{project.current_phase} is not a gate phase.")

    rollback_to = GATE_ROLLBACK[project.current_phase]

    decision = GateDecision(
        project_id=project.id,
        gate=project.current_phase,
        decision="rejected",
        notes=notes,
        payload_before=payload_before,
        decided_at=datetime.now(timezone.utc),
    )
    db.add(decision)

    project.current_phase = rollback_to
    project.updated_at = datetime.now(timezone.utc)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def edit_gate(
    db: AsyncSession,
    project: Project,
    notes: str | None = None,
    payload_before: dict | None = None,
    payload_after: dict | None = None,
) -> Project:
    """Edit + approve: logs the edit, stores new payload, then advances."""
    if not is_gate(project.current_phase):
        raise StateMachineError(f"{project.current_phase} is not a gate phase.")

    decision = GateDecision(
        project_id=project.id,
        gate=project.current_phase,
        decision="edited",
        notes=notes,
        payload_before=payload_before,
        payload_after=payload_after,
        decided_at=datetime.now(timezone.utc),
    )
    db.add(decision)

    nxt = next_phase(project.current_phase)
    if nxt is None:
        raise StateMachineError("No phase after current gate.")
    project.current_phase = nxt
    project.updated_at = datetime.now(timezone.utc)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def save_artifact(
    db: AsyncSession,
    project_id: str,
    phase: str,
    artifact_type: str,
    content: dict,
) -> PhaseArtifact:
    """Persist a phase artifact."""
    artifact = PhaseArtifact(
        project_id=project_id,
        phase=phase,
        artifact_type=artifact_type,
        content=content,
    )
    db.add(artifact)
    await db.commit()
    await db.refresh(artifact)
    return artifact


async def get_latest_artifact(
    db: AsyncSession,
    project_id: str,
    phase: str,
    artifact_type: str | None = None,
) -> PhaseArtifact | None:
    """Get most recent artifact for a given phase."""
    stmt = (
        select(PhaseArtifact)
        .where(PhaseArtifact.project_id == project_id)
        .where(PhaseArtifact.phase == phase)
    )
    if artifact_type:
        stmt = stmt.where(PhaseArtifact.artifact_type == artifact_type)
    stmt = stmt.order_by(PhaseArtifact.created_at.desc()).limit(1)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
