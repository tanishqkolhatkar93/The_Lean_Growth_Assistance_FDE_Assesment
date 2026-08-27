# Agent Transcript — Phase 3: Knowledge Base & Ingestion Pipeline

**Phase:** Phase 3 — Ingestion, Cleaning & Chunking  
**Objective:** Ingest podcast transcripts from Markdown and JSON formats, strip noise, and generate semantic chunks.

## Key Decisions & Implementation Steps
1. **Ad & Sponsor Removal:** Built `backend/data/cleaner.py` using pattern matching to strip mid-roll sponsor reads, promo codes, audio timestamps (`[00:14:22]`), and audio cues.
2. **Semantic Sliding Window Chunking:** Configured 250–500 token windowing with a 50-token overlap in `backend/data/chunker.py` to preserve contextual continuity.
3. **Idempotency & Hash Indexing:** Generated `SHA-256` content hashes for transcripts to avoid redundant re-indexing on successive runs.
