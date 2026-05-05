"""Report builder — assembles the final Markdown report from all phase artifacts."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
import markdown
from fpdf import FPDF


def build_markdown_report(
    project: dict,
    estimates: list[dict],
    sources: list[dict],
    synthesis: dict,
    gate_decisions: list[dict],
    report_draft: dict,
) -> str:
    """
    Build the final structured Markdown report from all components.
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    validated_sources = [s for s in sources if s.get("trust_status") == "validated"]
    excluded_sources = [s for s in sources if s.get("trust_status") == "excluded"]

    # ── Build estimate tables ────────────────────────────────────────
    estimate_table = "| Metric | P10 | P50 | P90 | Unit | Method | Confidence |\n"
    estimate_table += "|--------|-----|-----|-----|------|--------|------------|\n"
    for est in estimates:
        metric_label = est.get("metric", "").replace("_", " ").title()
        estimate_table += (
            f"| {metric_label} "
            f"| {est.get('p10', 'N/A'):,.2f} "
            f"| {est.get('p50', 'N/A'):,.2f} "
            f"| {est.get('p90', 'N/A'):,.2f} "
            f"| {est.get('unit', '')} "
            f"| {est.get('method', '')} "
            f"| {est.get('confidence_note', '')} |\n"
        )

    # ── Build source table ───────────────────────────────────────────
    source_table = "| # | Source | Confidence | Status | Notes |\n"
    source_table += "|---|--------|------------|--------|-------|\n"
    for i, src in enumerate(validated_sources, 1):
        source_table += (
            f"| {i} | [{src.get('title', 'Unknown')}]({src.get('url', '#')}) "
            f"| {src.get('confidence', 'N/A')} "
            f"| ✅ Validated "
            f"| {src.get('human_notes', '') or '-'} |\n"
        )

    # ── Build assumptions list ───────────────────────────────────────
    all_assumptions = []
    for est in estimates:
        if est.get("assumptions"):
            all_assumptions.extend(est["assumptions"])
    if synthesis.get("assumptions"):
        all_assumptions.extend(synthesis["assumptions"])
    assumptions_md = "\n".join(f"- {a}" for a in all_assumptions) if all_assumptions else "- None identified."

    # ── Build gaps list ──────────────────────────────────────────────
    gaps = synthesis.get("gaps", [])
    gaps_md = "\n".join(f"- {g}" for g in gaps) if gaps else "- No significant gaps identified."

    # ── Build derivation details ─────────────────────────────────────
    derivation_sections = []
    for est in estimates:
        if est.get("derivation"):
            derivation_sections.append(
                f"### {est.get('metric', '').replace('_', ' ').title()}\n\n"
                f"```\n{est['derivation']}\n```"
            )

    # ── Build audit trail ────────────────────────────────────────────
    audit_lines = []
    for gd in gate_decisions:
        audit_lines.append(
            f"| {gd.get('gate', '')} | {gd.get('decision', '')} | "
            f"{gd.get('decided_at', '')} | {gd.get('notes', '') or '-'} |"
        )
    audit_table = "| Gate | Decision | Timestamp | Notes |\n|------|----------|-----------|-------|\n"
    audit_table += "\n".join(audit_lines) if audit_lines else "| - | - | - | - |"

    # ── Assemble full report ─────────────────────────────────────────
    report = f"""# Market Research Report

**Market:** {project.get('market', 'N/A')}
**Geography:** {project.get('geography', 'N/A')}
**Time Horizon:** {project.get('time_horizon', 'N/A')}
**Analysis Depth:** {project.get('depth', 'standard')}
**Generated:** {now}

---

## 1. Executive Summary

{report_draft.get('executive_summary', 'Not available.')}

---

## 2. Methodology

{report_draft.get('methodology', 'Not available.')}

### 2.1 Sources Used

{source_table}

{f"**Excluded Sources ({len(excluded_sources)}):** " + ", ".join(s.get("title", "?") for s in excluded_sources) if excluded_sources else ""}

### 2.2 Analytical Framework

- Bottom-up and top-down estimation where data permits
- IQR-based outlier detection
- 3-point estimation (P10 / P50 / P90) from source distribution
- Interpolation with explicit labeling when fewer than 3 data points

---

## 3. Market Definition & Scope

{report_draft.get('market_definition', 'Not available.')}

---

## 4. Key Findings

{report_draft.get('key_findings', 'Not available.')}

### Summary Estimates

{estimate_table}

---

## 5. Assumptions & Limitations

{report_draft.get('assumptions_and_limitations', 'Not available.')}

### All Assumptions

{assumptions_md}

---

## 6. Data Gaps

{report_draft.get('data_gaps', 'Not available.')}

{gaps_md}

---

## 7. Recommended Next Actions

{report_draft.get('next_actions', 'Not available.')}

---

## Appendix A: Calculation Derivations

{"".join(derivation_sections) if derivation_sections else "No detailed derivations available."}

---

## Appendix B: Audit Trail

{audit_table}

---

*Report generated by IntakeMarketSearch PoC — {now}*
"""

    return report


async def save_report(project_id: str, markdown_content: str) -> str:
    """Save markdown report to disk and return file path."""
    report_dir = Path(settings.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    filename = f"report_{project_id}.md"
    file_path = report_dir / filename
    file_path.write_text(markdown_content, encoding="utf-8")
    return str(file_path)


async def save_pdf_report(project_id: str, markdown_content: str) -> str:
    """Convert markdown to PDF and save to disk, returning the file path."""
    report_dir = Path(settings.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    
    # Convert markdown to HTML (enabling tables extension)
    html_content = markdown.markdown(markdown_content, extensions=['tables'])
    
    # Replace some basic tags that FPDF might struggle with
    html_content = html_content.replace("<hr />", "<br>")
    
    # Strip emojis and characters outside of latin-1 to avoid FPDF exceptions with built-in fonts
    html_content = html_content.encode("latin-1", "ignore").decode("latin-1")
    
    pdf = FPDF()
    pdf.add_page()
    # Set a default font (helvetica is built-in)
    pdf.set_font("helvetica", size=11)
    
    # Write HTML to PDF
    pdf.write_html(html_content)

    filename = f"report_{project_id}.pdf"
    file_path = report_dir / filename
    
    # Generate PDF using fpdf2
    pdf.output(str(file_path))
    
    return str(file_path)
