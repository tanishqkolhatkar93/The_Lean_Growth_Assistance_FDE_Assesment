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
                                  │ Subprocess IPC
                                  ▼
                        ┌───────────────────┐
                        │ Python AI Core    │
                        │ (APIRouter)       │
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
- **Docker & Docker Compose**: (Optional, for containerized deployment)
- **Ollama**: (Optional, for local inference)
- **Google Gemini API Key**: (Optional, for cloud inference via `gemini-2.5-flash`)

---

## Quickstart & Setup

### 1. Clone & Install Dependencies
```bash
# Install Node.js frontend & proxy dependencies
npm install

# (Optional) Verify Python environment
python3 --version
```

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

# Optional: Local Ollama Provider
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2

# Database Connection (PostgreSQL + pgvector or local SQLite fallback)
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/lenny_growth
DB_FALLBACK_TO_SQLITE=true
SQLITE_DB_PATH=backend/data/lenny_assistant.db

# App Configuration
PORT=3000
APP_URL=http://localhost:3000
```

---

## Transcript Ingestion

The knowledge base can ingest transcripts from raw Markdown files (`.md`) or structured JSON dumps (`.json`):

```bash
# Ingest transcripts from the agent-transcripts directory
python3 -m backend.data.loader --input agent-transcripts

# Ingest transcripts from the data/raw directory
python3 -m backend.data.loader --input data/raw

# Dry run / inspection mode
python3 -m backend.data.loader --input agent-transcripts --dry-run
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
3. Pull the default recommended model:
   ```bash
   ollama pull llama3.2
   ```

### Google Gemini Setup (Cloud Provider)
1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/).
2. Set the `GEMINI_API_KEY` in your `.env` file or environment:
   ```bash
   export GEMINI_API_KEY="your-gemini-key"
   ```

### Deterministic Offline Synthesis (Built-in Fallback)
If neither Ollama nor Gemini is available, the system automatically uses its internal deterministic synthesis engine to ensure zero-crash evaluation and testing.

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

Run the comprehensive 76-test suite covering retrieval, routing, skills, security, and resilience:

```bash
python3 -m unittest discover backend/tests
```

### Test Suite Coverage:
- **API Tests (`test_api.py`):** Health check, session creation, message routing, artifact endpoints.
- **Database & Persistence Tests (`test_persistence.py`):** PostgreSQL/SQLite migrations, session isolation.
- **Ingestion & Idempotency Tests (`test_loader.py`, `test_idempotency.py`):** Sponsor stripping, chunking, hash-based deduplication.
- **Retrieval & Grounding Tests (`test_retriever.py`, `test_qa.py`):** Dense vector search, relevance thresholding, guest attribution.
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
| **PostgreSQL connection failure** | The application automatically falls back to local SQLite storage when `DB_FALLBACK_TO_SQLITE=true`. |
| **Empty or ungrounded responses** | Verify transcripts have been ingested using `python3 -m backend.data.loader --input agent-transcripts`. |
| **Port 3000 already in use** | Ensure no existing process is running on port 3000 (`lsof -i :3000`). |

---

## Project Structure

```text
.
├── agent-transcripts/          # Podcast transcript knowledge source files
├── backend/
│   ├── agent/                  # Agent router and specialized skills (QA, Ship30, Artifact)
│   ├── api/                    # REST API router, service layer, CLI bridge, schemas
│   ├── data/                   # Data loader, cleaner, chunker, and database storage
│   ├── db/                     # PostgreSQL + pgvector connection, migrations, repository
│   ├── eval/                   # Evaluation runner and benchmark datasets
│   ├── llm/                    # Provider abstraction (Ollama, Gemini, Deterministic)
│   ├── models/                 # Data models (TranscriptChunk, QAResponse, Session, Artifact)
│   ├── observability/          # Structured telemetry logger and secret scrubbing engine
│   ├── retrieval/              # Dense vector retriever, embeddings, GroundedQAService
│   ├── security/               # Defense-in-depth HTML sanitizer and CSP definitions
│   └── tests/                  # 76-test unit and integration test suite
├── docs/                       # PRD, Architecture, and UI/UX Design System documents
├── src/                        # React 18 frontend components, styles, and API client
├── Dockerfile                  # Multi-stage production container build
├── docker-compose.yml          # Full-stack Docker Compose configuration
├── package.json                # Node.js dependencies and build scripts
├── server.ts                   # Express.js production server and Vite development proxy
└── README.md                   # Complete system documentation
```
