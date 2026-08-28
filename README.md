# The Lenny Growth Assistant

An executive-grade, production-ready conversational AI assistant that ingests, indexes, and synthesizes the knowledge base of **Lenny's Podcast**. Built for product managers, growth leaders, and founders to explore grounded insights, generate Ship 30 for 30 Atomic Essays, and render HTML/Markdown artifacts inside an isolated, defense-in-depth sandbox.

---

## Architecture Overview

```text
                                USER
                                  │
                                  ▼
                        ┌───────────────────┐
                        │  React 18 Client  │
                        │  (Tailwind CSS)   │
                        └─────────┬─────────┘
                                  │ HTTP / Port 3000
                                  ▼
                        ┌───────────────────┐
                        │  Express.js Proxy │
                        └─────────┬─────────┘
                                  │ HTTP (proxy to FastAPI)
                                  ▼
                        ┌───────────────────┐
                        │ FastAPI + uvicorn │
                        │  Python AI Core   │
                        └─────────┬─────────┘
                                  │
                                  ▼
                        ┌───────────────────┐
                        │   Agent Router    │
                        └─────────┬─────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              ▼                   ▼                   ▼
         ┌──────────┐      ┌─────────────┐     ┌──────────────┐
         │ QASkill  │      │ Ship30Skill │     │ArtifactSkill │
         └────┬─────┘      └──────┬──────┘     └──────┬───────┘
              └───────────────────┼───────────────────┘
                                  │
                                  ▼
                        ┌───────────────────┐
                        │ Vector Retriever  │
                        └─────────┬─────────┘
                                  │
                  ┌───────────────┴───────────────┐
                  ▼                               ▼
       ┌─────────────────────┐         ┌─────────────────────┐
       │ PostgreSQL+pgvector │         │   SQLite Storage    │
       └─────────────────────┘         └─────────────────────┘
```

---

## Prerequisites

- **Node.js**: Version 18+ or 20+
- **Python**: Version 3.10+
- **Python backend deps**: Install with `python3 -m pip install -r backend/requirements.txt` (FastAPI, uvicorn, psycopg2, anthropic)
- **Docker & Docker Compose**: (Optional, for containerized deployment)
- **Ollama**: (Optional, for local inference — mandatory for the local demo)
- **Google Gemini API Key**: (Optional, for cloud inference via `gemini-2.5-flash`)
- **Anthropic API Key**: (Optional, for Claude cloud inference + the Claude Agent backend)

---

## Quickstart & Setup

### 1. Clone & Install Dependencies
```bash
# Install Node.js frontend & proxy dependencies
npm install

# (Optional) Verify Python environment
python3 --version   # macOS/Linux
# python --version  # Windows

# Install Python backend dependencies (FastAPI, uvicorn, psycopg2, etc.)
# macOS/Linux:
python3 -m pip install -r backend/requirements.txt
# Windows:
# python -m pip install -r backend/requirements.txt
```

> **Cross-platform note:** This project supports macOS, Linux, and Windows. On Windows, use `python` in place of `python3` in all commands (e.g. `python -m backend.retrieval.ingest`). The Node proxy (`server.ts`) auto-detects the correct Python command at runtime — it prefers `python3`/`python` on macOS/Linux and `python`/`py` on Windows, and also honors a `PYTHON_CMD` environment variable to override the detection.

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Edit `.env` to configure your preferred providers and database credentials:
```env
# Optional: Google Gemini Cloud Provider
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash

# Optional: Anthropic Claude Cloud Provider + Claude Agent backend
ANTHROPIC_API_KEY=your_anthropic_api_key_here
ANTHROPIC_MODEL=claude-sonnet-4-5
AGENT_BACKEND=auto   # 'auto' (Claude agent when key present) | 'disabled'

# Optional: Local Ollama Provider (default / mandatory for local demo)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:latest

# Optional: default inference provider when none selected per request
LLM_PROVIDER=ollama   # 'ollama' | 'gemini' | 'anthropic' | 'deterministic'

# Database Connection (PostgreSQL + pgvector or local SQLite fallback)
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/lenny_growth
DB_FALLBACK_TO_SQLITE=true
SQLITE_DB_PATH=backend/data/lenny_assistant.db

# App Configuration
PORT=3000
PYTHON_API_PORT=8000   # internal FastAPI (uvicorn) backend port
APP_URL=http://localhost:3000
```

---

## Transcript Ingestion

The knowledge base can ingest transcripts from raw Markdown files (`.md`) or structured JSON dumps (`.json`):

```bash
# Ingest transcripts from the agent-transcripts directory
python3 -m backend.retrieval.ingest --data-dir agent-transcripts

# Ingest transcripts from the data/raw directory
python3 -m backend.retrieval.ingest --data-dir data/raw

# Dry run / inspection mode
python3 -m backend.retrieval.ingest --data-dir agent-transcripts --dry-run
```

**Features:**
- **Ad & Sponsor Removal:** Automatically detects and strips podcast ad reads, mid-rolls, and audio artifacts.
- **Semantic Sliding-Window Chunking:** Generates 250–500 token chunks with 50-token contextual overlaps.
- **Idempotent Ingestion:** Calculates content hashes (`SHA256`) to skip already-indexed transcripts.

---

## Model Provider Setup

### Local Ollama Setup (Default Local Provider)
1. Install Ollama from [ollama.ai](https://ollama.ai).
2. Start the Ollama service:
   ```bash
   ollama serve
   ```
3. Pull the default recommended model (used by `.env`):
   ```bash
   ollama pull llama3:latest
   ```

### Google Gemini Setup (Cloud Provider)
1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/).
2. Set the `GEMINI_API_KEY` in your `.env` file or environment:
   ```bash
   export GEMINI_API_KEY="your-gemini-key"
   ```

### Deterministic Offline Synthesis (Built-in Fallback)
If neither Ollama nor Gemini (nor Anthropic) is available, the system automatically uses its internal deterministic synthesis engine to ensure zero-crash evaluation and testing.

### Anthropic Claude Provider & Agent Backend (Cloud Provider)
The system includes an **Anthropic Claude provider** (`ANTHROPIC_API_KEY`) and an agent layer built on the **Anthropic Claude Agent SDK**.
- Set `ANTHROPIC_API_KEY` (and optional `ANTHROPIC_MODEL`, default `claude-sonnet-4-5`) to enable live Claude inference and the Claude agent backend.
- Without a key, the **rule-based agent router** is used automatically (keyless demo fallback) so the app always works.
- Control the active agent backend with `AGENT_BACKEND` (`auto` | `disabled`). Inspect the active backend at `GET /api/agent/backend`.

### Flexible LLM Provider Toggle
Select the inference provider per request (or globally via the `LLM_PROVIDER` env var): `ollama` (local), `gemini` (cloud), `anthropic` (cloud), or `deterministic` (offline). Available providers and their health are surfaced at `GET /api/models`.

### FastAPI (Primary Backend)
The Python backend runs as a **FastAPI** app (`backend/api/fastapi_app.py`) served by uvicorn. The Node/Express server (`server.ts`) starts it as the primary backend and proxies all `/api/*` and `/health*` traffic to it over HTTP. Interactive API docs are auto-generated at `https://localhost:<PYTHON_API_PORT>/docs` (default port `8000`) and OpenAPI schema at `/openapi.json`.

---

## Running the Application

### Development Mode
```bash
npm run dev
```
The application will start on **`http://localhost:3000`**.

### Production Build & Run
```bash
npm run build
npm start
```

### Docker Compose (Full Stack with PostgreSQL + pgvector)
To run the full stack including PostgreSQL with `pgvector` and Ollama:
```bash
docker compose up --build
```
Access the application at `http://localhost:3000`.

---

## Testing & Quality Assurance

Run the comprehensive 87-test suite covering retrieval, routing, skills, security, and resilience:

```bash
python3 -m unittest discover backend/tests
```

On Windows, use `python` instead: `python -m unittest discover backend/tests`.

### Test Suite Coverage:
- **API Tests (`test_api.py`):** Health check, session creation, message routing, artifact endpoints.
- **Database & Persistence Tests (`test_persistence.py`):** PostgreSQL/SQLite migrations, session isolation.
- **Ingestion & Idempotency Tests (`test_loader.py`, `test_idempotency.py`):** Sponsor stripping, chunking, hash-based deduplication.
- **Retrieval & Grounding Tests (`test_retriever.py`, `test_qa.py`):** Dense vector search, relevance thresholding, guest attribution, and the out-of-scope relevance guard — declining irrelevant queries instead of citing coincidental matches, while avoiding over-declining genuine questions under semantic embedders.
- **Agent Routing Tests (`test_agent_routing.py`):** Intent classification for QA, Ship30, and Artifact routes.
- **Artifact Generation Tests (`test_phase7_artifacts.py`):** Markdown essay and HTML component generation and persistence.
- **Artifact Security Tests (`test_phase8_security.py`):** Defense-in-depth validation against script injection, event handlers, javascript URIs, and iframe escaping.
- **Resilience & Observability Tests (`test_phase9_resilience_and_observability.py`):** Telemetry KPI validation, secret scrubbing, and graceful handling of provider outages, missing keys, timeouts, and malformed inputs.

---

## Observability & Structured Telemetry

The application outputs structured JSON logs to stderr for auditability and monitoring. Every request emits a standardized telemetry payload:

```json
{
  "timestamp": "2026-08-27T09:21:43.035367+00:00",
  "request_id": "req-5c8a13b1523f",
  "session_id": "session-4b5dd4f55fcf",
  "provider": "gemini",
  "model": "gemini-2.5-flash",
  "retrieved_chunk_count": 4,
  "retrieval_latency_ms": 14.5,
  "llm_latency_ms": 180.2,
  "total_latency_ms": 194.7,
  "artifact_type": "markdown",
  "error_type": null,
  "status": "success",
  "route": "ship30",
  "grounded": true
}
```

### Strict Secret Hygiene
All API keys (`AIza...`), bearer tokens, passwords, and database connection strings are automatically scrubbed and redacted before outputting to logs.

---

## Artifact Security & Defense-in-Depth

HTML/Markdown artifacts generated by the model undergo multi-layered protection:

1. **HTML Sanitization (`backend/security/sanitizer.py`):** Removes `<script>`, `<iframe>`, `object`, `embed`, inline event handlers (`onclick`, `onload`, `onerror`), and `javascript:` URIs.
2. **Database Storage:** Sanitized content is persisted with clean markup.
3. **Content Security Policy (CSP):** Enforces `default-src 'none'; style-src 'unsafe-inline'; img-src data: https:; font-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none';`.
4. **Sandboxed Iframe:** Renders inside an iframe with `sandbox=""` (blocking script execution, top-level navigation, and same-origin cookie/DOM access).

---

## Troubleshooting & Common Questions

| Issue | Resolution |
| :--- | :--- |
| **Ollama connection refused** | Ensure Ollama is running (`ollama serve`) or switch to Gemini Cloud / Deterministic mode in the Model Selector. |
| **Gemini API Key missing** | Add `GEMINI_API_KEY=your_key` to `.env` or select Ollama / Offline mode. |
| **Anthropic API key missing** | Add `ANTHROPIC_API_KEY=your_key` to `.env` to enable Claude; otherwise the rule-based agent router + deterministic/offline fallback is used automatically. |
| **FastAPI backend not ready** | Ensure Python deps are installed (`python3 -m pip install -r backend/requirements.txt`) so `fastapi`/`uvicorn` are present; the Express proxy waits for the FastAPI backend on `PYTHON_API_PORT` (default 8000). |
| **PostgreSQL connection failure** | The application automatically falls back to local SQLite storage when `DB_FALLBACK_TO_SQLITE=true`. |
| **Empty or ungrounded responses** | Verify transcripts have been ingested using `python3 -m backend.retrieval.ingest --data-dir agent-transcripts` (`python` on Windows). |
| **Port 3000 already in use** | Ensure no existing process is running on port 3000 (`lsof -i :3000`). |

---

## Project Structure

```text
.
├── agent-transcripts/          # Podcast transcript knowledge source files
├── backend/
│   ├── agent/                  # Agent router, Claude Agent SDK integration, skills (QA, Ship30, Artifact)
│   ├── api/                    # FastAPI app, REST router, service layer, CLI bridge, schemas
│   ├── data/                   # Data loader, cleaner, chunker, and database storage
│   ├── db/                     # PostgreSQL + pgvector connection, migrations, repository
│   ├── eval/                   # Evaluation runner and benchmark datasets
│   ├── llm/                    # Provider abstraction (Ollama, Gemini, Anthropic, Deterministic)
│   ├── models/                 # Data models (TranscriptChunk, QAResponse, Session, Artifact)
│   ├── observability/          # Structured telemetry logger and secret scrubbing engine
│   ├── retrieval/              # Dense vector retriever, embeddings, GroundedQAService
│   ├── security/               # Defense-in-depth HTML sanitizer and CSP definitions
│   └── tests/                  # 87-test unit and integration test suite
├── docs/                       # PRD, Architecture, and UI/UX Design System documents
├── src/                        # React 18 frontend components, styles, and API client
├── Dockerfile                  # Multi-stage production container build
├── docker-compose.yml          # Full-stack Docker Compose configuration
├── package.json                # Node.js dependencies and build scripts
├── server.ts                   # Express.js production server and Vite development proxy
└── README.md                   # Complete system documentation
```
