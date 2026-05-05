"""Document ingestion service — parse, summarize, extract facts from uploads."""

from __future__ import annotations

import os
from pathlib import Path

from app.config import settings
from app.services import openai_service


def _ensure_upload_dir() -> Path:
    p = Path(settings.upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


async def save_upload(filename: str, content: bytes) -> str:
    """Save uploaded file bytes to disk, return file path."""
    upload_dir = _ensure_upload_dir()
    file_path = upload_dir / filename

    # Avoid name collisions
    counter = 1
    while file_path.exists():
        stem = Path(filename).stem
        suffix = Path(filename).suffix
        file_path = upload_dir / f"{stem}_{counter}{suffix}"
        counter += 1

    file_path.write_bytes(content)
    return str(file_path)


def detect_file_type(filename: str) -> str:
    """Detect file type from extension."""
    ext = Path(filename).suffix.lower()
    type_map = {
        ".pdf": "pdf",
        ".docx": "docx",
        ".doc": "doc",
        ".txt": "txt",
        ".csv": "csv",
        ".md": "markdown",
    }
    return type_map.get(ext, "unknown")


async def extract_text(file_path: str, file_type: str) -> str:
    """Extract text content from a file using appropriate method."""
    if file_type in ("txt", "markdown", "csv"):
        return Path(file_path).read_text(errors="replace")

    # Use unstructured for complex formats
    try:
        from unstructured.partition.auto import partition
        elements = partition(filename=file_path)
        return "\n\n".join(str(el) for el in elements)
    except ImportError:
        # Fallback: try reading as text
        try:
            return Path(file_path).read_text(errors="replace")
        except Exception:
            return "[Could not extract text from this file format. Install 'unstructured' for full support.]"
    except Exception as e:
        return f"[Error extracting text: {str(e)}]"


async def process_document(
    file_path: str,
    file_type: str,
    market: str,
    geography: str,
) -> tuple[str, list[str]]:
    """
    Full document processing pipeline:
    1. Extract text
    2. Summarize via OpenAI
    3. Extract key facts
    Returns (summary, extracted_facts).
    """
    text = await extract_text(file_path, file_type)

    if not text or text.startswith("["):
        return text, []

    try:
        result = await openai_service.summarize_document(text, market, geography)
        return result.summary, result.key_facts
    except Exception as e:
        # Graceful degradation: return raw text truncated
        return f"[AI summarization failed: {e}]\n\n{text[:2000]}...", []
