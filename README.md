# IntakeMarketSearch

Human-orchestrated market research, market sizing, and report generation PoC.

## Overview

A web-based tool that guides a market analyst through a structured 10-phase workflow with 4 explicit human approval gates. The AI assists with research, synthesis, and calculation — but never silently advances past a validation checkpoint.

### Key Features

- **10-phase workflow** — Intake → Documents → Scope → Prompt → Research → Triangulation → Report
- **4 human gates** — Prompt approval, source validation, calculation review, report sign-off
- **3-point estimates** — P10/P50/P90 with full derivation and assumption labeling
- **Source management** — Discover, validate, exclude, and audit research sources
- **Dual AI engines** — OpenAI (synthesis) + Perplexity (web research with citations)
- **Persistent state** — Resume projects after server restart (SQLite)

## Prerequisites

- Python 3.11+
- Node.js 18+
- npm
- OpenAI API key
- Perplexity API key

## Getting a Perplexity API Key

1. Go to [perplexity.ai](https://www.perplexity.ai) and sign up / log in
2. Navigate to **Settings → API** (or go to [perplexity.ai/settings/api](https://www.perplexity.ai/settings/api))
3. Click **Generate** to create a new API key
4. Copy the key (starts with `pplx-`)
5. Add credits to your API account (pay-as-you-go billing)
6. Enter the key in the app Settings page or in `backend/.env`

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure API keys (option A: .env file)
cp .env.example .env
# Edit .env with your keys

# Start the backend
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies (already done if you cloned fresh)
npm install

# Start the dev server
npm run dev
```

### 3. Open the App

- Frontend: [http://localhost:3000](http://localhost:3000)
- Backend API: [http://localhost:8000/docs](http://localhost:8000/docs) (Swagger UI)

### 4. Configure API Keys

You can set API keys either via:
- **`.env` file** in the `backend/` directory
- **Settings page** in the UI at [http://localhost:3000/settings](http://localhost:3000/settings)

## Workflow

```
Phase 0 · Intake         → Define market, geography, time horizon
Phase 1 · Documents      → Upload existing research/data
Phase 2 · Scope          → AI refines market definition
Phase 3 · Prompt         → AI generates research prompt
🚧 GATE 1               → Human approves prompt
Phase 5 · Quick Research  → Perplexity fast search
🚧 GATE 2               → Human validates sources
Phase 7 · Deep Research   → Perplexity deep analysis
Phase 8 · Triangulation   → Statistical cross-checking
🚧 GATE 3               → Human approves calculations
Phase 9 · Report          → AI drafts final report
🚧 GATE 4               → Human approves report
✅ COMPLETED             → Report published
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router, TypeScript) |
| Backend | FastAPI (Python, async) |
| Database | SQLite (via SQLAlchemy + aiosqlite) |
| AI — Synthesis | OpenAI API (gpt-4o, structured outputs) |
| AI — Research | Perplexity API (sonar, sonar-deep-research) |
| Document Parsing | unstructured library |
| PDF Export | WeasyPrint (HTML → PDF) |

## Project Structure

```
IntakeMarketSearch/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Settings & API keys
│   │   ├── database.py          # SQLite async setup
│   │   ├── models/              # ORM models (6 tables)
│   │   ├── schemas/             # Pydantic request/response
│   │   ├── routers/             # API endpoints
│   │   └── services/
│   │       ├── state_machine.py # Phase orchestration
│   │       ├── openai_service.py
│   │       ├── perplexity_service.py
│   │       ├── document_service.py
│   │       ├── triangulation.py # Statistical engine
│   │       └── report_builder.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx         # Home — project list
│   │   │   ├── settings/        # API key management
│   │   │   └── projects/[id]/   # Main workspace
│   │   └── lib/
│   │       ├── api.ts           # API client
│   │       └── types.ts         # TypeScript types
│   └── package.json
│
└── README.md
```

## API Documentation

Once the backend is running, visit [http://localhost:8000/docs](http://localhost:8000/docs) for the full interactive API documentation (Swagger UI).
