"""Phases router — triggers AI phases and manages workflow progression."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.project import Project
from app.models.document import Document
from app.models.source import Source
from app.models.estimate import Estimate
from app.schemas.project import ProjectResponse
from app.schemas.document import DocumentResponse
from app.services import state_machine as sm
from app.services import openai_service, perplexity_service, document_service
from app.services.triangulation import DataPoint, triangulate_all
from app.services import report_builder

router = APIRouter(prefix="/api/projects/{project_id}/phases", tags=["phases"])


async def _get_project(project_id: str, db: AsyncSession) -> Project:
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# ── Phase 0 → 1: Complete intake, advance to DOCUMENTS ──────────────

@router.post("/intake", response_model=ProjectResponse)
async def complete_intake(project_id: str, db: AsyncSession = Depends(get_db)):
    """Mark intake as complete and advance to document upload phase."""
    project = await _get_project(project_id, db)
    if project.current_phase != "INTAKE":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not INTAKE")

    # Validate required fields are present
    if not project.market or not project.geography or not project.time_horizon:
        raise HTTPException(400, "Market, geography, and time_horizon are required before proceeding")

    project = await sm.advance(db, project, "DOCUMENTS")
    return project


# ── Phase 1: Upload documents ───────────────────────────────────────

@router.post("/documents", response_model=list[DocumentResponse])
async def upload_documents(
    project_id: str,
    files: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
):
    """Upload and process documents (Phase 1)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "DOCUMENTS":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not DOCUMENTS")

    results = []
    for f in files:
        content = await f.read()
        file_type = document_service.detect_file_type(f.filename)
        file_path = await document_service.save_upload(f.filename, content)

        # Process the document
        summary, facts = await document_service.process_document(
            file_path, file_type, project.market, project.geography
        )

        doc = Document(
            project_id=project_id,
            filename=f.filename,
            file_path=file_path,
            file_type=file_type,
            summary=summary,
            extracted_facts=facts,
        )
        db.add(doc)
        results.append(doc)

    await db.commit()
    for doc in results:
        await db.refresh(doc)

    return results


@router.post("/documents/complete", response_model=ProjectResponse)
async def complete_documents(project_id: str, db: AsyncSession = Depends(get_db)):
    """Finish document upload phase and advance to scope refinement."""
    project = await _get_project(project_id, db)
    if project.current_phase != "DOCUMENTS":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not DOCUMENTS")
    project = await sm.advance(db, project, "SCOPE_REFINEMENT")
    return project


# ── Phase 2: Scope Refinement ───────────────────────────────────────

@router.post("/refine-scope")
async def refine_scope(project_id: str, db: AsyncSession = Depends(get_db)):
    """Run AI-assisted scope refinement (Phase 2)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "SCOPE_REFINEMENT":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not SCOPE_REFINEMENT")

    # Gather document summaries
    doc_result = await db.execute(
        select(Document).where(Document.project_id == project_id)
    )
    docs = doc_result.scalars().all()
    summaries = [d.summary for d in docs if d.summary]

    result = await openai_service.refine_scope(
        market=project.market,
        geography=project.geography,
        time_horizon=project.time_horizon,
        depth=project.depth,
        document_summaries=summaries,
    )

    # Save artifact
    await sm.save_artifact(
        db, project_id, "SCOPE_REFINEMENT", "refinement",
        result.model_dump(),
    )

    # Advance to prompt generation
    project = await sm.advance(db, project, "PROMPT_GENERATION")

    return {
        "project": ProjectResponse.model_validate(project),
        "scope_refinement": result.model_dump(),
    }


# ── Phase 3: Generate research prompt ───────────────────────────────

@router.post("/generate-prompt")
async def generate_prompt(project_id: str, db: AsyncSession = Depends(get_db)):
    """Generate the detailed research prompt (Phase 3)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "PROMPT_GENERATION":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not PROMPT_GENERATION")

    # Get scope refinement artifact
    scope_artifact = await sm.get_latest_artifact(db, project_id, "SCOPE_REFINEMENT", "refinement")
    scope_data = scope_artifact.content if scope_artifact else {}

    # Get document summaries
    doc_result = await db.execute(
        select(Document).where(Document.project_id == project_id)
    )
    docs = doc_result.scalars().all()
    summaries = [d.summary for d in docs if d.summary]

    result = await openai_service.generate_research_prompt(
        market=project.market,
        geography=project.geography,
        time_horizon=project.time_horizon,
        depth=project.depth,
        scope_refinement=scope_data,
        document_summaries=summaries,
    )

    # Save artifact
    await sm.save_artifact(
        db, project_id, "PROMPT_GENERATION", "prompt",
        result.model_dump(),
    )

    # Advance to gate
    project = await sm.advance(db, project, "GATE_PROMPT")

    return {
        "project": ProjectResponse.model_validate(project),
        "prompt": result.model_dump(),
    }


# ── Phase 5: Quick Research ─────────────────────────────────────────

@router.post("/quick-research")
async def run_quick_research(project_id: str, db: AsyncSession = Depends(get_db)):
    """Execute quick research pass using Perplexity (Phase 5)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "QUICK_RESEARCH":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not QUICK_RESEARCH")

    # Get the approved prompt
    prompt_artifact = await sm.get_latest_artifact(db, project_id, "PROMPT_GENERATION", "prompt")
    if not prompt_artifact:
        raise HTTPException(400, "No approved research prompt found")

    prompt_data = prompt_artifact.content
    research_prompt = prompt_data.get("research_prompt", "")
    search_queries = prompt_data.get("search_queries", [])

    # Run Perplexity quick research
    result = await perplexity_service.quick_research(research_prompt, search_queries)

    # Save citations as sources
    for citation in result.citations:
        source = Source(
            project_id=project_id,
            url=citation,
            title=citation.split("/")[2] if "/" in citation else citation,
            snippet="Discovered during quick research",
            confidence="medium",
            trust_status="pending",
            discovered_in="quick_research",
        )
        db.add(source)

    # Extract facts from research results
    facts = await openai_service.extract_facts(
        result.content, project.market, project.geography, project.time_horizon
    )

    # Save artifact
    await sm.save_artifact(
        db, project_id, "QUICK_RESEARCH", "insights",
        {
            "content": result.content,
            "citations": result.citations,
            "facts": facts.model_dump(),
            "model_used": result.model_used,
        },
    )

    await db.commit()

    # Advance to source validation gate
    project = await sm.advance(db, project, "GATE_SOURCES")

    return {
        "project": ProjectResponse.model_validate(project),
        "insights": {
            "content": result.content[:3000],
            "citations_count": len(result.citations),
            "facts_count": len(facts.facts),
        },
    }


# ── Phase 7: Deep Research ──────────────────────────────────────────

@router.post("/deep-research")
async def run_deep_research(project_id: str, db: AsyncSession = Depends(get_db)):
    """Execute deep research with validated sources only (Phase 7)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "DEEP_RESEARCH":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not DEEP_RESEARCH")

    # Get validated sources
    source_result = await db.execute(
        select(Source)
        .where(Source.project_id == project_id)
        .where(Source.trust_status == "validated")
    )
    validated_sources = source_result.scalars().all()
    validated_urls = [s.url for s in validated_sources]

    # Get prompt
    prompt_artifact = await sm.get_latest_artifact(db, project_id, "PROMPT_GENERATION", "prompt")
    prompt_data = prompt_artifact.content if prompt_artifact else {}
    research_prompt = prompt_data.get("research_prompt", "")
    search_queries = prompt_data.get("search_queries", [])

    # Run deep research using GPT-5.5
    from app.services.openai_service import deep_research_advanced
    result = await deep_research_advanced(
        research_prompt, validated_urls, search_queries
    )

    # Add new citations as sources
    for citation in result.citations:
        existing = await db.execute(
            select(Source)
            .where(Source.project_id == project_id)
            .where(Source.url == citation)
        )
        if not existing.scalar_one_or_none():
            source = Source(
                project_id=project_id,
                url=citation,
                title=citation.split("/")[2] if "/" in citation else citation,
                snippet="Discovered during deep research",
                confidence="medium",
                trust_status="pending",
                discovered_in="deep_research",
            )
            db.add(source)

    # Extract facts
    facts = await openai_service.extract_facts(
        result.content, project.market, project.geography, project.time_horizon
    )

    # Save artifact
    await sm.save_artifact(
        db, project_id, "DEEP_RESEARCH", "insights",
        {
            "content": result.content,
            "citations": result.citations,
            "facts": facts.model_dump(),
            "model_used": result.model_used,
        },
    )

    await db.commit()

    # Advance to triangulation
    project = await sm.advance(db, project, "TRIANGULATION")

    return {
        "project": ProjectResponse.model_validate(project),
        "deep_insights": {
            "content_length": len(result.content),
            "new_citations": len(result.citations),
            "facts_extracted": len(facts.facts),
        },
    }


# ── Phase 8: Triangulation ──────────────────────────────────────────

@router.post("/triangulate")
async def run_triangulation(project_id: str, db: AsyncSession = Depends(get_db)):
    """Cross-check and triangulate all market data (Phase 8)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "TRIANGULATION":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not TRIANGULATION")

    # Gather all facts from quick and deep research
    all_data_points: list[DataPoint] = []

    for phase in ["QUICK_RESEARCH", "DEEP_RESEARCH"]:
        artifact = await sm.get_latest_artifact(db, project_id, phase, "insights")
        if artifact and artifact.content:
            facts_data = artifact.content.get("facts", {})
            facts_list = facts_data.get("facts", []) if isinstance(facts_data, dict) else []
            for fact in facts_list:
                try:
                    dp = DataPoint(
                        value=float(fact.get("value", 0)),
                        unit=fact.get("unit", "USD"),
                        source_id=fact.get("source_context", "unknown"),
                        source_title=fact.get("source_context", "unknown"),
                        confidence=fact.get("confidence", "medium"),
                        metric=fact.get("metric", "unknown"),
                        context=fact.get("source_context", ""),
                    )
                    all_data_points.append(dp)
                except (ValueError, TypeError):
                    continue

    # Run triangulation
    from app.services.openai_service import triangulate_codex
    # Map Python data points to raw dictionaries for AI
    dp_dicts = [{
        "value": dp.value, "unit": dp.unit, "source_id": dp.source_id,
        "source_title": dp.source_title, "confidence": dp.confidence,
        "metric": dp.metric, "context": dp.context
    } for dp in all_data_points]
    
    estimates_data = await triangulate_codex(dp_dicts)

    # Save estimates to database
    for est in estimates_data:
        db_estimate = Estimate(
            project_id=project_id,
            metric=est["metric"],
            method=est["method"],
            p10=est["p10"],
            p50=est["p50"],
            p90=est["p90"],
            unit=est["unit"],
            assumptions=est["assumptions"],
            derivation=est["derivation"],
            source_ids=est["source_ids"],
        )
        db.add(db_estimate)

    # AI synthesis
    source_result = await db.execute(
        select(Source)
        .where(Source.project_id == project_id)
        .where(Source.trust_status == "validated")
    )
    validated_sources = source_result.scalars().all()

    facts_for_synthesis = [
        {"metric": dp.metric, "value": dp.value, "unit": dp.unit,
         "source": dp.source_title, "confidence": dp.confidence}
        for dp in all_data_points
    ]
    sources_for_synthesis = [
        {"url": s.url, "title": s.title, "confidence": s.confidence}
        for s in validated_sources
    ]

    synthesis = await openai_service.synthesize_findings(
        facts_for_synthesis, sources_for_synthesis,
        project.market, project.geography, project.time_horizon,
    )

    # Save artifacts
    await sm.save_artifact(
        db, project_id, "TRIANGULATION", "estimates",
        {
            "estimates": [
                {
                    "metric": e["metric"], "method": e["method"],
                    "p10": e["p10"], "p50": e["p50"], "p90": e["p90"],
                    "unit": e["unit"], "assumptions": e["assumptions"],
                    "derivation": e["derivation"], "source_ids": e["source_ids"],
                    "confidence_note": e["confidence_note"],
                    "n_sources": len(e["source_ids"]),
                    "outliers_removed": [],
                }
                for e in estimates_data
            ],
            "synthesis": synthesis.model_dump(),
        },
    )

    await db.commit()

    # Advance to calculation review gate
    project = await sm.advance(db, project, "GATE_CALCULATIONS")

    return {
        "project": ProjectResponse.model_validate(project),
        "estimates": [
            {"metric": e["metric"], "p10": e["p10"], "p50": e["p50"], "p90": e["p90"],
             "unit": e["unit"], "confidence_note": e["confidence_note"]}
            for e in estimates_data
        ],
        "synthesis_summary": synthesis.methodology_narrative[:500],
    }


# ── Phase 9: Report Generation ──────────────────────────────────────

@router.post("/generate-report")
async def generate_report(project_id: str, db: AsyncSession = Depends(get_db)):
    """Generate the final market research report (Phase 9)."""
    project = await _get_project(project_id, db)
    if project.current_phase != "REPORT_GENERATION":
        raise HTTPException(400, f"Project is in phase {project.current_phase}, not REPORT_GENERATION")

    # Gather all data
    triangulation_artifact = await sm.get_latest_artifact(
        db, project_id, "TRIANGULATION", "estimates"
    )
    estimates_data = triangulation_artifact.content.get("estimates", []) if triangulation_artifact else []
    synthesis_data = triangulation_artifact.content.get("synthesis", {}) if triangulation_artifact else {}

    source_result = await db.execute(
        select(Source).where(Source.project_id == project_id)
    )
    all_sources = [
        {"url": s.url, "title": s.title, "confidence": s.confidence,
         "trust_status": s.trust_status, "human_notes": s.human_notes}
        for s in source_result.scalars().all()
    ]

    from app.models.gate_decision import GateDecision as GDModel
    gd_result = await db.execute(
        select(GDModel).where(GDModel.project_id == project_id)
    )
    gate_decisions = [
        {"gate": g.gate, "decision": g.decision,
         "decided_at": str(g.decided_at), "notes": g.notes}
        for g in gd_result.scalars().all()
    ]

    project_data = {
        "name": project.name, "market": project.market,
        "geography": project.geography, "time_horizon": project.time_horizon,
        "depth": project.depth,
    }

    # AI report draft
    report_draft = await openai_service.draft_report(
        project_data, estimates_data, all_sources, synthesis_data, gate_decisions
    )

    # Build full markdown report
    markdown = report_builder.build_markdown_report(
        project_data, estimates_data, all_sources,
        synthesis_data, gate_decisions, report_draft.model_dump(),
    )

    # Save reports
    file_path = await report_builder.save_report(project_id, markdown)
    pdf_file_path = await report_builder.save_pdf_report(project_id, markdown)

    # Save artifact
    await sm.save_artifact(
        db, project_id, "REPORT_GENERATION", "report",
        {"markdown": markdown, "file_path": file_path, "pdf_file_path": pdf_file_path},
    )

    # Advance to report approval gate
    project = await sm.advance(db, project, "GATE_REPORT")

    return {
        "project": ProjectResponse.model_validate(project),
        "report_preview": markdown[:2000],
    }

@router.patch("/artifacts/{phase_name}/{artifact_type}")
async def update_artifact(
    project_id: str,
    phase_name: str,
    artifact_type: str,
    content: dict,
    db: AsyncSession = Depends(get_db)
):
    """Update an existing artifact's content."""
    from app.models.phase_artifact import PhaseArtifact
    from sqlalchemy import select

    result = await db.execute(
        select(PhaseArtifact)
        .where(PhaseArtifact.project_id == project_id)
        .where(PhaseArtifact.phase == phase_name)
        .where(PhaseArtifact.artifact_type == artifact_type)
        .order_by(PhaseArtifact.created_at.desc())
    )
    artifact = result.scalars().first()
    if not artifact:
        raise HTTPException(404, "Artifact not found")
    
    artifact.content = content
    await db.commit()
    return {"status": "updated"}
