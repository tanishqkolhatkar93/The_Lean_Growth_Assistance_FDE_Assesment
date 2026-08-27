# Coding Agent Transcripts & Architectural Audit Logs

This directory contains the development phase logs, architecture decisions, and operational records of the **Lenny Growth Assistant** build lifecycle.

## Overview of Development Phases

| Phase | Title | Summary |
|---|---|---|
| [Phase 1: Foundation](./phase-01-foundation.md) | Initial Architecture & Repository Setup | Establishes the decoupled TypeScript/Node/Python stack, repository layout, and core data contracts. |
| [Phase 2: UI Shell](./phase-02-ui.md) | Frontend Workspace & Artifact Viewer | Implements the responsive 3-pane UI, model switcher, source citation badges, and sandboxed viewer. |
| [Phase 3: Knowledge Base](./phase-03-knowledge-base.md) | Transcript Ingestion & Preprocessing | Implements idempotent loader, sponsor ad cleaning, and sliding-window semantic chunking. |
| [Phase 4: RAG Engine](./phase-04-rag.md) | Dense Vector Retrieval & Grounding | Builds embedding layer, cosine similarity search, relevance thresholding, and citation attribution. |
| [Phase 5: Agent & Models](./phase-05-agent-models.md) | Model Abstraction & Intent Router | Implements Ollama local, Gemini cloud, and deterministic fallback providers with intent routing. |
| [Phase 6: Chat & Persistence](./phase-06-chat.md) | Session Isolation & PostgreSQL Storage | Implements session isolation, PostgreSQL + pgvector persistence, and SQLite fallback. |
| [Phase 7: Ship 30 & Artifacts](./phase-07-ship30-artifacts.md) | Ship 30 Essay & UI Artifact Skills | Implements 1,250-word Atomic Essay generator and interactive HTML/Markdown artifact skills. |
| [Phase 8: Security](./phase-08-security.md) | Defense-in-Depth Artifact Security | Validates multi-layer defense against XSS, script injection, iframe escaping, and CSP violations. |
| [Phase 9: Deployment](./phase-09-deployment.md) | Docker, Observability & Resilience | Establishes Docker Compose, structured JSON telemetry, secret scrubbing, and automated testing. |

---

## Agent Session Logging Standard & Hygiene

1. **Strict Secret Redaction:** All API keys (`AIza...`), bearer tokens, passwords, and private connection strings are scrubbed.
2. **Honest Attribution:** Records represent factual implementation steps, tool runs, test outputs, and architectural trade-offs without synthetic simulation.
