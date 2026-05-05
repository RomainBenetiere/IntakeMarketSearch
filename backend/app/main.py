"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import projects, phases, gates, sources, reports, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create tables and directories."""
    await init_db()
    Path("./data/uploads").mkdir(parents=True, exist_ok=True)
    Path("./data/reports").mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="IntakeMarketSearch",
    description="Human-orchestrated market research, sizing, and report generation PoC",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(projects.router)
app.include_router(phases.router)
app.include_router(gates.router)
app.include_router(sources.router)
app.include_router(reports.router)
app.include_router(settings.router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "IntakeMarketSearch"}
