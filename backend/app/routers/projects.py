"""Projects router — CRUD for research projects."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectListResponse

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(body: ProjectCreate, db: AsyncSession = Depends(get_db)):
    """Create a new market research project (Phase 0 — Intake)."""
    project = Project(
        name=body.name,
        market=body.market,
        geography=body.geography,
        time_horizon=body.time_horizon,
        depth=body.depth,
        current_phase="INTAKE",
        status="active",
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("", response_model=ProjectListResponse)
async def list_projects(db: AsyncSession = Depends(get_db)):
    """List all projects."""
    result = await db.execute(select(Project).order_by(Project.created_at.desc()))
    projects = result.scalars().all()
    return ProjectListResponse(projects=projects, total=len(projects))


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single project with its current state."""
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    """Permanently delete a project and all associated cascading records."""
    from sqlalchemy import delete
    from app.models.document import Document
    from app.models.phase_artifact import PhaseArtifact
    from app.models.gate_decision import GateDecision
    from app.models.estimate import Estimate
    from app.models.source import Source

    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Manually cascade delete related models
    await db.execute(delete(Document).where(Document.project_id == project_id))
    await db.execute(delete(PhaseArtifact).where(PhaseArtifact.project_id == project_id))
    await db.execute(delete(GateDecision).where(GateDecision.project_id == project_id))
    await db.execute(delete(Estimate).where(Estimate.project_id == project_id))
    await db.execute(delete(Source).where(Source.project_id == project_id))
    
    await db.delete(project)
    await db.commit()
    return None
