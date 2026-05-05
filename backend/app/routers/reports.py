"""Reports router — retrieve final reports and artifacts."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.project import Project
from app.models.phase_artifact import PhaseArtifact
from app.schemas.report import ReportResponse

router = APIRouter(prefix="/api/projects/{project_id}/report", tags=["reports"])


@router.get("", response_model=ReportResponse)
async def get_report(project_id: str, db: AsyncSession = Depends(get_db)):
    """Get the final generated report."""
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    result = await db.execute(
        select(PhaseArtifact)
        .where(PhaseArtifact.project_id == project_id)
        .where(PhaseArtifact.phase == "REPORT_GENERATION")
        .where(PhaseArtifact.artifact_type == "report")
        .order_by(PhaseArtifact.created_at.desc())
        .limit(1)
    )
    artifact = result.scalar_one_or_none()

    if not artifact:
        raise HTTPException(404, "Report not yet generated")

    return ReportResponse(
        project_id=project_id,
        markdown=artifact.content.get("markdown", ""),
        generated_at=str(artifact.created_at),
    )


@router.get("/pdf")
async def get_pdf_report(project_id: str, db: AsyncSession = Depends(get_db)):
    """Download the final generated report as a PDF."""
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    result = await db.execute(
        select(PhaseArtifact)
        .where(PhaseArtifact.project_id == project_id)
        .where(PhaseArtifact.phase == "REPORT_GENERATION")
        .where(PhaseArtifact.artifact_type == "report")
        .order_by(PhaseArtifact.created_at.desc())
        .limit(1)
    )
    artifact = result.scalar_one_or_none()

    if not artifact or "pdf_file_path" not in artifact.content:
        raise HTTPException(404, "PDF Report not yet generated")

    pdf_path = artifact.content["pdf_file_path"]
    
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"Market_Research_Report_{project_id}.pdf"
    )



@router.get("/artifacts")
async def get_all_artifacts(project_id: str, db: AsyncSession = Depends(get_db)):
    """Get all phase artifacts for a project."""
    result = await db.execute(
        select(PhaseArtifact)
        .where(PhaseArtifact.project_id == project_id)
        .order_by(PhaseArtifact.created_at.asc())
    )
    artifacts = result.scalars().all()
    return [
        {
            "id": a.id,
            "phase": a.phase,
            "artifact_type": a.artifact_type,
            "content": a.content,
            "created_at": str(a.created_at),
        }
        for a in artifacts
    ]
