"""Sources router — manage discovered research sources."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.source import Source
from app.schemas.source import SourceResponse, SourceUpdate

router = APIRouter(prefix="/api/projects/{project_id}/sources", tags=["sources"])


@router.get("", response_model=list[SourceResponse])
async def list_sources(project_id: str, db: AsyncSession = Depends(get_db)):
    """List all sources for a project."""
    result = await db.execute(
        select(Source)
        .where(Source.project_id == project_id)
        .order_by(Source.created_at.asc())
    )
    return result.scalars().all()


@router.patch("/{source_id}", response_model=SourceResponse)
async def update_source(
    project_id: str,
    source_id: str,
    body: SourceUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a source's confidence, trust status, or notes."""
    source = await db.get(Source, source_id)
    if not source or source.project_id != project_id:
        raise HTTPException(404, "Source not found")

    if body.confidence is not None:
        if body.confidence not in ("high", "medium", "low"):
            raise HTTPException(400, "confidence must be high, medium, or low")
        source.confidence = body.confidence

    if body.trust_status is not None:
        if body.trust_status not in ("pending", "validated", "excluded"):
            raise HTTPException(400, "trust_status must be pending, validated, or excluded")
        source.trust_status = body.trust_status

    if body.human_notes is not None:
        source.human_notes = body.human_notes

    db.add(source)
    await db.commit()
    await db.refresh(source)
    return source


@router.post("/bulk-validate")
async def bulk_validate_sources(
    project_id: str,
    body: dict,
    db: AsyncSession = Depends(get_db),
):
    """Bulk update source statuses. Body: {validated: [id,...], excluded: [id,...]}"""
    validated_ids = body.get("validated", [])
    excluded_ids = body.get("excluded", [])

    result = await db.execute(
        select(Source).where(Source.project_id == project_id)
    )
    sources = result.scalars().all()

    updated = 0
    for source in sources:
        if source.id in validated_ids:
            source.trust_status = "validated"
            updated += 1
        elif source.id in excluded_ids:
            source.trust_status = "excluded"
            updated += 1

    await db.commit()
    return {"updated": updated}
