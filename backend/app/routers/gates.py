"""Gates router — human approval checkpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.project import Project
from app.models.gate_decision import GateDecision
from app.schemas.project import ProjectResponse
from app.schemas.gate import GateAction, GateDecisionResponse
from app.services import state_machine as sm

router = APIRouter(prefix="/api/projects/{project_id}/gates", tags=["gates"])


async def _get_project(project_id: str, db: AsyncSession) -> Project:
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/{gate_id}/decide")
async def decide_gate(
    project_id: str,
    gate_id: str,
    body: GateAction,
    db: AsyncSession = Depends(get_db),
):
    """
    Process a human gate decision.
    gate_id must match the current project phase (e.g., GATE_PROMPT).
    """
    project = await _get_project(project_id, db)

    if project.current_phase != gate_id:
        raise HTTPException(
            400,
            f"Project is in phase {project.current_phase}, cannot process gate {gate_id}",
        )

    if not sm.is_gate(gate_id):
        raise HTTPException(400, f"{gate_id} is not a gate phase")

    # Get current artifact for this gate's producing phase
    producing_phase = sm.GATE_ROLLBACK.get(gate_id, "")
    artifact = await sm.get_latest_artifact(db, project_id, producing_phase)
    payload_before = artifact.content if artifact else None

    if body.decision == "approved":
        project = await sm.approve_gate(
            db, project,
            notes=body.notes,
            payload_before=payload_before,
        )
    elif body.decision == "rejected":
        project = await sm.reject_gate(
            db, project,
            notes=body.notes,
            payload_before=payload_before,
        )
    elif body.decision == "edited":
        # Save the edited content as a new artifact
        if body.edited_content and producing_phase:
            await sm.save_artifact(
                db, project_id, producing_phase,
                artifact.artifact_type if artifact else "edited",
                body.edited_content,
            )
        project = await sm.edit_gate(
            db, project,
            notes=body.notes,
            payload_before=payload_before,
            payload_after=body.edited_content,
        )
    else:
        raise HTTPException(400, f"Invalid decision: {body.decision}. Must be approved/rejected/edited")

    return {
        "project": ProjectResponse.model_validate(project),
        "gate": gate_id,
        "decision": body.decision,
        "new_phase": project.current_phase,
    }


@router.get("", response_model=list[GateDecisionResponse])
async def list_gate_decisions(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get all gate decisions for a project (audit trail)."""
    result = await db.execute(
        select(GateDecision)
        .where(GateDecision.project_id == project_id)
        .order_by(GateDecision.decided_at.asc())
    )
    return result.scalars().all()
