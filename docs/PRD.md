# The Lenny Growth Assistant — Product Requirements Document (PRD)

## 1. Executive Summary & Problem Framing

**Product Name:** The Lenny Growth Assistant  
**Domain:** Product Management, Growth Strategy, and Venture Acceleration  
**Target Platform:** Web-based operational workspace (Desktop-first, Responsive)

### 1.1 The Core Problem
Product managers, founders, and growth leaders face an overwhelming volume of business advice, framework fragmentation, and theoretical frameworks that fail in execution. While **Lenny's Podcast** represents one of the world's highest-density repositories of tactical wisdom from world-class operators (e.g., Brian Chesky, Elena Verna, Casey Winters, Shreyas Doshi, Marty Cagan), accessing actionable insights during daily decision-making is burdened by high friction:
1. **Unstructured Audio/Text Scarcity:** Searching across 150+ hours of podcast interviews for specific tactical guidance (e.g., pricing thresholds, PLG viral loops, retention inflection points) is slow and imprecise.
2. **Hallucination & Lack of Attribution:** Standard LLMs invent plausible-sounding frameworks without verifiable citations or real-world operator context.
3. **Execution Gap:** Product managers need operational artifacts (Ship 30 for 30 atomic essays, comparison matrices, launch checklists, and interactive UI cards) rather than generic chat summaries.

### 1.2 The Solution
The Lenny Growth Assistant is a specialized AI application that combines **dense vector retrieval over podcast transcripts**, **dynamic agent skill routing**, **multi-model inference flexibility (Local Ollama & Cloud Gemini)**, and a **sandboxed artifact execution environment**. It delivers grounded, quote-attributed answers and compiles production-ready growth frameworks with zero hallucination.

---

## 2. User Personas & Jobs-To-Be-Done (JTBD)

### 2.1 Target Personas
| Persona | Role & Context | Core Motivation | Key Pain Point |
|---|---|---|---|
| **P1: Senior Product Manager / Group PM** | Scaling a B2B or consumer product in a high-growth environment | Needs validated frameworks for prioritization, retention modeling, and team culture. | Generic AI advice lacks real-world operator proof points and executive rigor. |
| **P2: Growth Leader / Growth Engineer** | Optimizing acquisition loops, pricing monetization, and viral mechanics | Needs exact heuristics, benchmark metrics, and conversion experiments from top practitioners. | Cannot easily cross-reference strategies between different domain experts (e.g., Elena Verna vs. Casey Winters). |
| **P3: Early-Stage Founder** | Finding product-market fit, structuring product culture, and executing Ship 30 essays | Needs rapid synthesis of proven founder playbooks (e.g., Brian Chesky's founder mode, Superhuman PMF engine). | Limited time; requires immediate, actionable essays and UI checklists ready to share. |

### 2.2 Core Jobs-To-Be-Done (JTBD)
- **Job 1 (Grounded Tactical Discovery):** *"When I am designing a growth loop or pricing model, I want to query the collective insights of Lenny's podcast guests so that I can make data-informed strategic decisions backed by verified operator evidence."*
- **Job 2 (Executive Content Synthesis):** *"When I need to align my leadership team or write a company newsletter, I want to convert transcript insights into a 1,250-word Ship 30 for 30 Atomic Essay with a strong hook, subheadings, and bold metrics so that I can communicate clearly and persuasively."*
- **Job 3 (Visual Framework Generation):** *"When evaluating competing methodologies (e.g., PLG vs. Sales-Led), I want interactive comparison tables and HTML/CSS component cards so that I can embed and distribute actionable tools immediately."*

---

## 3. Success Metrics & Measurable KPIs

| Metric Category | Key Performance Indicator | Target SLA / Goal | Measurement Method |
|---|---|---|---|
| **Retrieval Accuracy** | Hit Rate @ 3 (Hit@3) | $\ge 95\%$ | Automated benchmark evaluation suite (`backend/eval/evaluate_retrieval.py`) |
| **Retrieval Quality** | Mean Reciprocal Rank (MRR) | $\ge 0.90$ | Automated 20-query benchmark harness |
| **Grounding Precision** | Transcript Citation Rate on Factual Claims | $100\%$ | Verified episode title, guest name, and timestamp badge per claim |
| **Hallucination Prevention** | Rejection Rate on Out-of-Scope Queries | $100\%$ | Returns explicit "insufficient evidence" notice on ungrounded queries |
| **Security SLA** | XSS Injection & Script Breakout | Zero Vulnerabilities | Multi-tier defense (HTML whitelist sanitizer, CSP header, empty iframe sandbox) |
| **Operational Latency** | Vector Retrieval Latency | $< 50\text{ ms}$ | Structured JSON telemetry logs (`retrieval_latency_ms`) |
| **System Uptime & Resilience** | Graceful Degradation on Dependency Failures | Zero Process Crashes | Verified fallbacks for Ollama offline, Gemini missing key, DB disconnects |

---

## 4. Scope & Feature Prioritization (MoSCoW Framework)

### 4.1 Must-Have (MVP — Fully Implemented)
- **Dense Vector Transcript Retrieval:** Semantic vector search with pgvector (PostgreSQL) and SQLite fallback, cosine similarity, and 250–500 token sliding-window chunking.
- **Dynamic Agent Routing:** Deterministic pattern classifier directing queries to `QASkill`, `Ship30Skill`, and `ArtifactSkill`.
- **Multi-Model Provider Abstraction:** Configurable support for Local Ollama (`llama3.2`), Cloud Gemini (`gemini-2.5-flash`), and Deterministic Offline Synthesis.
- **Ship 30 for 30 Atomic Essay Generator:** 1,250-word essay skill enforcing 1-3-1 hook, 3–5 narrative pillars, bold metrics, and takeaway.
- **Sandboxed Artifact Viewer:** Split-screen dual-mode viewer (Visual Preview / Clean Syntax Source) with copy-to-clipboard and export.
- **Multi-Layer Defense-in-Depth Security:** HTML sanitization, CSP header injection, and `sandbox=""` iframe isolation.
- **Database Persistence & Session Isolation:** Full persistence for sessions, messages, and artifacts with session isolation.
- **Docker Compose Topology:** One-command reproducible startup for `app`, `postgres` (pgvector), and `ollama`.

### 4.2 Should-Have (V1.1 Enhancements)
- **Streaming Tokens via Server-Sent Events (SSE):** Real-time chunk streaming for ultra-low time-to-first-token perception.
- **Multi-Episode Comparative Synthesis:** Side-by-side juxtaposition of opposing operator viewpoints (e.g., Chesky vs. Cagan).
- **Session Tagging & Folder Organization:** Grouping chats by strategic project (e.g., "PLG 2026", "Pricing Overhaul").

### 4.3 Explicit Non-Goals (Out of Scope by Design)
- **No Ungrounded General Chat:** The assistant will NOT act as a general-purpose conversational LLM for topics outside product, growth, and Lenny's podcast domain.
- **No Direct Audio Transcription in UI:** Raw audio processing is handled upstream during the offline ingestion pipeline; the production application works exclusively with structured text transcripts.
- **No External Cloud Storage Dependencies (AWS S3, GCP Buckets):** Artifacts and database records remain self-contained within PostgreSQL/SQLite and local volumes.
- **No User Account / Billing Paywalls:** Designed as a focused, high-trust operational tool without promotional friction or multi-tenant SaaS billing overhead.

---

## 5. Assumptions, Constraints & Fact Separation

### 5.1 Verified Facts
- Lenny's Podcast transcripts contain rich, recurring discussions around growth loops, product culture, founder mode, pricing, and metrics from verified industry practitioners.
- Local Ollama running `llama3.2` on port 11434 enables zero-cloud privacy and offline capability.
- Google Gemini (`gemini-2.5-flash`) provides high-speed cloud generation with generous rate limits.

### 5.2 Explicit Assumptions
- Evaluators and end users access the application through modern evergreen browsers (Chrome, Firefox, Safari, Edge) supporting iframes with CSP and CSS flexbox/grid.
- Evaluator machines running Docker Desktop will have at least 4 GB to 8 GB RAM allocated if local Ollama container execution is chosen.

---

## 6. Risks, Mitigations & Architectural Trade-offs

| Risk | Impact | Probability | Mitigation Strategy Implemented |
|---|---|---|---|
| **Ollama Daemon Offline** | High | Medium | UI displays clear advisory badge with remediation instructions; seamlessly falls back to Gemini or deterministic synthesizer without crashing. |
| **Missing / Invalid Gemini API Key** | Medium | Medium | Server catches authentication errors, logs redacting the URL key, and alerts user in the UI without crashing. |
| **PostgreSQL Container Unavailable** | High | Low | Application includes transparent SQLite repository fallback; `/health/ready` reports degraded status cleanly. |
| **Hostile / Malicious HTML in LLM Output** | Critical | Low | 4-layer defense pipeline: regex/whitelist sanitization, strict CSP headers, empty iframe sandbox (`sandbox=""`). |
| **Transcript Chunks Splitting Key Insights** | Medium | Medium | 50-token sliding window overlap and speaker-attributed metadata chunking ensure continuity of ideas across chunk boundaries. |
| **Ungrounded Prompt Hallucination** | High | Medium | Out-of-scope lexical relevance guard (`RETRIEVAL_RELEVANCE_GUARD`) declined on every turn: questions whose retrieved evidence fails the term-overlap check are declined. Strictness is embedder-aware (strict majority-of-terms for the deterministic/demo mode, lenient zero-overlap for semantic Gemini/Ollama modes to avoid over-declining paraphrased evidence); configurable cosine relevance threshold; assistant returns explicit insufficient evidence disclaimer when no matching transcript chunks exist. |
