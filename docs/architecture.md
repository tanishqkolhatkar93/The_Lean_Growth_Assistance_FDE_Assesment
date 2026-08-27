# The Lenny Growth Assistant — System Architecture

## 1. Architectural Overview

The Lenny Growth Assistant is built on a modular, decoupled full-stack architecture combining a React 18 + Tailwind CSS client, an Express.js orchestration proxy, and an asynchronous Python 3 backend containing the core AI, retrieval, database, and security engines.

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                CLIENT TIER (React 18 + Vite)                           │
│                                                                                        │
│  ┌─────────────────────────┐  ┌───────────────────────────┐  ┌───────────────────────┐ │
│  │ Session Sidebar Drawer  │  │ Chat Stream & Citations   │  │ Secure Artifact Panel │ │
│  │ - Session Switcher      │  │ - Model Provider Selector │  │ - Isolated Iframe     │ │
│  │ - Transcript Stats      │  │ - Message Flow            │  │ - Source Code Inspector│ │
│  └─────────────────────────┘  └───────────────────────────┘  └───────────────────────┘ │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │ HTTP / JSON API (Port 3000)
                                            ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              API & PROXY TIER (Node/Express)                           │
│  - Static Asset Serving (Vite / Production Static)                                     │
│  - REST Request Routing (/api/sessions, /api/messages, /api/artifacts, /api/models)    │
│  - Python Subprocess Invocation & Error Encapsulation                                  │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │ Stdio / Python Process Bridge
                                            ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                            PYTHON CORE BACKEND (Python 3.10)                           │
│                                                                                        │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │                                 API Router                                     │   │
│   └───────────────────────────────────────┬────────────────────────────────────────┘   │
│                                           │                                            │
│                                           ▼                                            │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │                        ChatAPIService & Orchestrator                           │   │
│   │ - Request Tracking (request_id, session_id)                                    │   │
│   │ - Telemetry & Structured Logging                                              │   │
│   └───────────────────┬────────────────────────────────────────┬───────────────────┘   │
│                       │                                        │                       │
│                       ▼                                        ▼                       │
│   ┌────────────────────────────────────────┐  ┌────────────────────────────────────┐   │
│   │              Agent Router              │  │         LLM Provider Layer         │   │
│   │ - Pattern Matching & Intent Classifier │  │ - OllamaLLMProvider (Local)        │   │
│   │ - Confidence Scoring                   │  │ - GeminiLLMProvider (Cloud)        │   │
│   └───────────────────┬────────────────────┘  │ - DeterministicSynthesisProvider   │   │
│                       │                       └────────────────────────────────────┘   │
│       ┌───────────────┼───────────────┐                          ▲                     │
│       ▼               ▼               ▼                          │                     │
│  ┌───────────┐ ┌─────────────┐ ┌───────────────┐                 │                     │
│  │  QASkill  │ │ Ship30Skill │ │ ArtifactSkill │─────────────────┘                     │
│  └─────┬─────┘ └──────┬──────┘ └──────┬────────┘                                       │
│        └──────────────┼───────────────┘                                                │
│                       │                                                                │
│                       ▼                                                                │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │                           Retriever & Embedder Layer                           │   │
│   │ - Dense Vector Semantic Search                                                 │   │
│   │ - Minimum Relevance Thresholding & Metadata Attribution                        │   │
│   └───────────────────────────────────┬────────────────────────────────────────────┘   │
│                                       │                                                │
│                       ┌───────────────┴───────────────┐                                │
│                       ▼                               ▼                                │
│        ┌────────────────────────────┐   ┌───────────────────────────┐                  │
│        │   PostgreSQL 16 + pgvector │   │    SQLite Fallback Engine │                  │
│        └────────────────────────────┘   └───────────────────────────┘                  │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Component Specifications

### 2.1 Agent Routing & Skill Architecture
The system decouples generic chat from domain-specialized execution pipelines:
- **`AgentRouter` (`backend/agent/router.py`):** Inspects user prompts for intent keywords, structural cues, and explicit format requests (`html`, `markdown`, `essay`, `ship30`, `compare`, etc.). Assigns a confidence score and topic parameter.
- **`QASkill` (`backend/agent/skills.py`):** Queries the `GroundedQAService`, applies strict grounding instructions, verifies evidence availability, and structures guest attribution.
- **`Ship30Skill` (`backend/agent/skills.py`):** Formats transcript evidence into a 1,250-word Atomic Essay following the Ship 30 for 30 writing rubric (Magnetic Hook, 3-5 major narrative pillars, bulleted frameworks, bold metrics, core takeaway).
- **`ArtifactSkill` (`backend/agent/skills.py`):** Synthesizes transcript facts into self-contained HTML components or Markdown comparison matrices and automatically sanitizes the markup.

### 2.2 Provider Abstraction & Model Switching
All skills interact with `BaseLLMProvider` (`backend/llm/provider.py`), shielding business logic from provider idiosyncrasies:
- **`OllamaLLMProvider`:** Connects to local Ollama endpoints (defaulting to `llama3.2` on port 11434). Handles connection timeouts and server downtime gracefully.
- **`GeminiLLMProvider`:** Connects to Google's Generative Language API (`gemini-2.5-flash`). Features URL key redaction in logging and granular authentication error checking.
- **`DeterministicSynthesisProvider`:** High-reliability offline synthesis engine ensuring that evaluator demos, unit tests, and network-isolated environments never fail.

### 2.3 Defense-in-Depth Artifact Security Pipeline
HTML artifacts are rendered in an isolated sandbox with multiple defensive perimeters:

```text
Untrusted LLM Output
        ↓
1. HTML Parsing & Whitelist Sanitization (Bleach/Regex stripping <script>, <iframe>, event handlers, javascript: URIs)
        ↓
2. Server-Side Artifact Persistence (Database storage with sanitized markup)
        ↓
3. Client-Side CSP Injection (Strict Content-Security-Policy blocking network calls & scripts)
        ↓
4. Sandboxed Iframe (sandbox="" disallowing allow-scripts, allow-same-origin, and allow-top-navigation)
        ↓
Visual Artifact Viewer (Safe rendering with zero parent window exposure)
```

---

## 3. Database Schema & Persistence Models

### 3.1 Entity Relationship Diagram
```text
  ┌─────────────────────────┐         ┌─────────────────────────┐
  │         sessions        │ 1     N │        messages         │
  ├─────────────────────────┤─────────├─────────────────────────┤
  │ session_id (PK)         │         │ message_id (PK)         │
  │ title                   │         │ session_id (FK)         │
  │ user_id                 │         │ role (user/asst/sys)    │
  │ created_at              │         │ content                 │
  │ updated_at              │         │ sources (JSON)          │
  └─────────────────────────┘         │ route (qa/ship30/art)   │
               │ 1                    │ model                   │
               │                      │ artifact_type           │
               │ N                    │ grounded (BOOL)         │
  ┌─────────────────────────┐         │ latency_ms              │
  │        artifacts        │         │ metadata (JSON)         │
  ├─────────────────────────┤         │ created_at              │
  │ artifact_id (PK)        │         └─────────────────────────┘
  │ session_id (FK)         │
  │ message_id (FK)         │
  │ type (markdown/html)    │
  │ content                 │
  │ created_at              │
  └─────────────────────────┘
```

### 3.2 Transcript Knowledge Base Tables
- **`transcript_documents`:** Parent episodes with raw content, cleaned content, metadata, and content hashes.
- **`transcript_chunks`:** Semantic chunks with guest name, episode title, token count, content, and `vector(768)` embedding representation.
