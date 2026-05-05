"""OpenAI service — structured outputs for synthesis, analysis, and drafting."""

from __future__ import annotations

import json
from typing import Any
from openai import AsyncOpenAI
from pydantic import BaseModel

from app.config import settings


def _get_client() -> AsyncOpenAI:
    """Build client using current settings (supports runtime key changes)."""
    from app.config import Settings
    s = Settings()
    return AsyncOpenAI(api_key=s.openai_api_key)


# ── Structured response models ──────────────────────────────────────

class DocumentSummaryResult(BaseModel):
    summary: str
    key_facts: list[str]


class ScopeRefinementResult(BaseModel):
    refined_market_definition: str
    geographic_boundary: str
    temporal_boundary: str
    segments: list[str]
    clarifying_questions: list[str]
    recommended_depth: str


class ResearchPromptResult(BaseModel):
    research_prompt: str
    focus_areas: list[str]
    search_queries: list[str]


class FactDetail(BaseModel):
    metric: str
    value: str
    unit: str
    source_context: str
    confidence: str

class FactExtractionResult(BaseModel):
    facts: list[FactDetail]
    narrative: str


class FindingDetail(BaseModel):
    metric: str
    values: list[str]
    interpretation: str

class SynthesisResult(BaseModel):
    methodology_narrative: str
    key_findings: list[FindingDetail]
    assumptions: list[str]
    gaps: list[str]


class TriangulatedEstimateResult(BaseModel):
    metric: str
    method: str
    p10: float
    p50: float
    p90: float
    unit: str
    assumptions: list[str]
    derivation: str
    source_ids: list[str]
    confidence_note: str


class TriangulationListResult(BaseModel):
    estimates: list[TriangulatedEstimateResult]


class ReportDraftResult(BaseModel):
    executive_summary: str
    methodology: str
    market_definition: str
    key_findings: str
    assumptions_and_limitations: str
    data_gaps: str
    next_actions: str


# ── Service functions ────────────────────────────────────────────────

async def summarize_document(text: str, market: str, geography: str) -> DocumentSummaryResult:
    """Summarize an uploaded document and extract key facts relevant to the market."""
    client = _get_client()
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a market research analyst. Summarize the following document "
                    "and extract key facts relevant to the specified market and geography. "
                    "Focus on quantitative data points, market sizes, growth rates, and "
                    "competitive information."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Market: {market}\nGeography: {geography}\n\n"
                    f"Document content:\n{text[:12000]}"
                ),
            },
        ],
        response_format=DocumentSummaryResult,
    )
    return completion.choices[0].message.parsed


async def refine_scope(
    market: str,
    geography: str,
    time_horizon: str,
    depth: str,
    document_summaries: list[str],
) -> ScopeRefinementResult:
    """Generate scope refinement based on intake + documents."""
    client = _get_client()
    docs_context = "\n---\n".join(document_summaries) if document_summaries else "No documents uploaded."
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model_advanced,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a senior market research strategist. Based on the user's brief "
                    "and any uploaded documents, produce a refined scope for the research. "
                    "Be precise about market boundaries, segments, and geography. "
                    "Ask only essential clarifying questions."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Market: {market}\n"
                    f"Geography: {geography}\n"
                    f"Time Horizon: {time_horizon}\n"
                    f"Desired Depth: {depth}\n\n"
                    f"Uploaded document summaries:\n{docs_context}"
                ),
            },
        ],
        response_format=ScopeRefinementResult,
    )
    return completion.choices[0].message.parsed


async def generate_research_prompt(
    market: str,
    geography: str,
    time_horizon: str,
    depth: str,
    scope_refinement: dict,
    document_summaries: list[str],
) -> ResearchPromptResult:
    """Generate a detailed research prompt for the quick research phase."""
    client = _get_client()
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model_advanced,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a master market research prompt engineer. Your job is to output "
                    "a highly structured, exhaustive, and incredibly detailed research directive. "
                    "DO NOT output a brief summary. Outline specific sub-topics, quantitative "
                    "metrics required (CAGR, market volume, P10/P50/P90 value, segmentation), "
                    "explicit methodologies to follow, and target demographic breakdowns. The prompt "
                    "must explicitly explicitly tell the autonomous research system exactly what variables, "
                    "competitors, saturation indices, and trends must be sourced. Be exhaustive. "
                    "Also generate 5-8 highly specific boolean search queries."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Market: {market}\n"
                    f"Geography: {geography}\n"
                    f"Time Horizon: {time_horizon}\n"
                    f"Depth: {depth}\n\n"
                    f"Refined Scope:\n{json.dumps(scope_refinement, indent=2)}\n\n"
                    f"Document Context:\n{'  |  '.join(document_summaries) if document_summaries else 'None'}"
                ),
            },
        ],
        response_format=ResearchPromptResult,
    )
    return completion.choices[0].message.parsed


async def extract_facts(
    research_text: str,
    market: str,
    geography: str,
    time_horizon: str,
) -> FactExtractionResult:
    """Extract structured facts from research results."""
    client = _get_client()
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a quantitative market analyst. Extract all numerical data "
                    "points from the research text. For each fact, specify: the metric name, "
                    "its value, the unit, the source context, and your confidence (high/medium/low). "
                    "Focus on market volume, market value, growth rates, market shares, "
                    "saturation levels, and penetration rates."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Market: {market}\nGeography: {geography}\n"
                    f"Time Horizon: {time_horizon}\n\n"
                    f"Research Text:\n{research_text[:15000]}"
                ),
            },
        ],
        response_format=FactExtractionResult,
    )
    return completion.choices[0].message.parsed


async def synthesize_findings(
    facts: list[dict],
    sources: list[dict],
    market: str,
    geography: str,
    time_horizon: str,
) -> SynthesisResult:
    """Synthesize extracted facts into a coherent analysis."""
    client = _get_client()
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model_advanced,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a senior market analyst. Synthesize the extracted facts into "
                    "a coherent analysis. Group findings by metric, identify agreements and "
                    "contradictions between sources, note assumptions, and highlight gaps. "
                    "For each metric, list all available values from different sources."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Market: {market}\nGeography: {geography}\n"
                    f"Time Horizon: {time_horizon}\n\n"
                    f"Extracted Facts:\n{json.dumps(facts, indent=2)}\n\n"
                    f"Validated Sources:\n{json.dumps(sources, indent=2)}"
                ),
            },
        ],
        response_format=SynthesisResult,
    )
    return completion.choices[0].message.parsed


async def draft_report(
    project_data: dict,
    estimates: list[dict],
    sources: list[dict],
    synthesis: dict,
    gate_decisions: list[dict],
) -> ReportDraftResult:
    """Generate the final report draft."""
    client = _get_client()
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model_advanced,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a senior market research report writer. Compile a professional "
                    "market research report using the provided data. The report must include: "
                    "executive summary, methodology, market definition, key findings with "
                    "3-point estimates (P10/P50/P90), assumptions and limitations, data gaps, "
                    "and recommended next actions. Use markdown formatting. "
                    "Be rigorous — label assumptions, cite sources, show derivations."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "project": project_data,
                        "estimates": estimates,
                        "validated_sources": sources,
                        "synthesis": synthesis,
                        "audit_trail": gate_decisions,
                    },
                    indent=2,
                    default=str,
                ),
            },
        ],
        response_format=ReportDraftResult,
    )
    return completion.choices[0].message.parsed


class DeepResearchResult(BaseModel):
    content: str
    citations: list[str]
    model_used: str

async def deep_research_advanced(
    prompt: str,
    validated_sources: list[str],
    search_queries: list[str],
) -> DeepResearchResult:
    """Phase 7 - Deep Research using OpenAI advanced model (GPT-5.5)."""
    client = _get_client()
    
    source_context = ""
    if validated_sources:
        source_context = (
            "\n\nContext based on validated sources:\n"
            + "\n".join(f"- {s}" for s in validated_sources)
        )
        
    enhanced_prompt = (
        f"{prompt}{source_context}\n\n"
        "Provide an exhaustive deep analysis covering:\n"
        "1. Market volume (units sold, subscribers, installations, etc.)\n"
        "2. Market value (revenue, spending, etc.) in USD\n"
        "3. Market saturation indicators\n"
        "4. Penetration rates and opportunity gaps\n"
        "5. Growth trajectories and ramp-up potential\n"
        "6. Competitive landscape and market share data\n"
        "Include specific quantitative estimations from authoritative sites."
    )

    completion = await client.chat.completions.create(
        model=settings.openai_model_advanced,
        messages=[
            {"role": "user", "content": enhanced_prompt}
        ],
    )
    
    return DeepResearchResult(
        content=completion.choices[0].message.content or "No content generated",
        citations=validated_sources,
        model_used=settings.openai_model_advanced
    )


async def triangulate_codex(data_points: list[dict]) -> list[dict]:
    """Phase 8 - Triangulation using GPT-5.2-Codex."""
    client = _get_client()
    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model_codex,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a quantitative statistical engine. Compute strict P10, P50, and P90 "
                    "estimates for the provided data points. Group them logically by metric. "
                    "Remove obvious outliers. Ensure mathematical derivations are correct."
                )
            },
            {
                "role": "user",
                "content": f"Compute strict triangulations for the following data points:\n{json.dumps(data_points, indent=2)}"
            }
        ],
        response_format=TriangulationListResult,
    )
    res = completion.choices[0].message.parsed
    return [e.model_dump() for e in res.estimates]

