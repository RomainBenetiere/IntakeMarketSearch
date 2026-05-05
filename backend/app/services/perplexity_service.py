"""Integration with Perplexity AI for live web research."""

from __future__ import annotations

from dataclasses import dataclass
from openai import AsyncOpenAI

from app.config import settings


def _get_client() -> AsyncOpenAI:
    """Build an OpenAI client configured for Perplexity's API."""
    from app.config import Settings
    s = Settings()
    return AsyncOpenAI(
        api_key=s.perplexity_api_key,
        base_url="https://api.perplexity.ai",
    )


@dataclass
class ResearchResult:
    content: str
    citations: list[str]
    model_used: str


def _extract_citations(response) -> list[str]:
    """Helper to safely extract citations from Perplexity's response dict."""
    try:
        raw = response.model_dump()
        return raw.get("citations", [])
    except Exception:
        return []


async def quick_research(prompt: str, search_queries: list[str]) -> ResearchResult:
    """
    Phase 5 — Quick Research via Perplexity (Sonar).
    """
    client = _get_client()
    all_content: list[str] = []
    all_citations: set[str] = set()

    # Main research prompt
    response = await client.chat.completions.create(
        model=settings.perplexity_model_quick,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a market research analyst. Provide detailed, factual, "
                    "data-driven market insights based on current web data. Include specific numbers, "
                    "percentages, and market sizes wherever possible."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )
    all_content.append(response.choices[0].message.content)
    for cite in _extract_citations(response):
        all_citations.add(cite)

    # Run supplementary queries
    for query in search_queries[:3]:
        try:
            resp = await client.chat.completions.create(
                model=settings.perplexity_model_quick,
                messages=[
                    {
                        "role": "system",
                        "content": "Provide specific current market data and statistics for the following query.",
                    },
                    {"role": "user", "content": query},
                ],
            )
            all_content.append(f"\n--- Query: {query} ---\n{resp.choices[0].message.content}")
            for cite in _extract_citations(resp):
                all_citations.add(cite)
        except Exception as e:
            all_content.append(f"\n--- Query: {query} ---\n[Search failed for this query: {e}]")

    return ResearchResult(
        content="\n\n".join(all_content),
        citations=list(all_citations),
        model_used=settings.perplexity_model_quick,
    )


async def deep_research(
    prompt: str,
    validated_sources: list[str],
    search_queries: list[str],
) -> ResearchResult:
    """
    Phase 7 — Deep Research via Perplexity (Sonar Pro).
    """
    client = _get_client()

    source_context = ""
    if validated_sources:
        source_context = (
            "\n\nContext based on validated sources:\n"
            + "\n".join(f"- {s}" for s in validated_sources)
        )

    enhanced_prompt = (
        f"{prompt}{source_context}\n\n"
        "Provide an exhaustive deep analysis using live data covering:\n"
        "1. Market volume (units sold, subscribers, installations, etc.)\n"
        "2. Market value (revenue, spending, etc.) in USD\n"
        "3. Market saturation indicators\n"
        "4. Penetration rates and opportunity gaps\n"
        "5. Growth trajectories and ramp-up potential\n"
        "6. Competitive landscape and market share data\n"
        "Include specific quantitative estimations from authoritative sites."
    )

    response = await client.chat.completions.create(
        model=settings.perplexity_model_deep,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a deep market research engine using live web search. "
                    "Extract specific, actual quantitative data and statistics. "
                ),
            },
            {"role": "user", "content": enhanced_prompt},
        ],
    )

    all_content: list[str] = [response.choices[0].message.content]
    all_citations: set[str] = set(_extract_citations(response))

    # Run deep queries for specific metrics
    for query in search_queries[:5]:
        try:
            resp = await client.chat.completions.create(
                model=settings.perplexity_model_deep,
                messages=[
                    {
                        "role": "system",
                        "content": "Search the live web for deep, exhaustive quantitative data for the following query.",
                    },
                    {"role": "user", "content": query},
                ],
            )
            all_content.append(f"\n--- Deep Query: {query} ---\n{resp.choices[0].message.content}")
            for cite in _extract_citations(resp):
                all_citations.add(cite)
        except Exception as e:
            all_content.append(f"\n--- Deep Query: {query} ---\n[Deep search failed: {e}]")

    return ResearchResult(
        content="\n\n".join(all_content),
        citations=list(all_citations),
        model_used=settings.perplexity_model_deep,
    )
