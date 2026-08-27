# Lenny's Podcast Transcripts Directory

This directory is the designated local repository for Lenny's Podcast transcript files for the knowledge base ingestion pipeline.

## Supported Formats

The ingestion loader (`backend.retrieval.loader`) automatically processes both **Markdown (`.md`)** and **JSON (`.json`)** transcript files.

### 1. Markdown Format (`.md`)
Transcripts can be placed directly or in guest subfolders (e.g. `data/transcripts/brian-chesky/transcript.md` or `data/transcripts/ep-120-brian-chesky.md`).

Markdown files support YAML frontmatter or standard header metadata:

```markdown
---
episode_id: "ep-120"
episode_title: "Brian Chesky on Designing Airbnb's Product Culture"
guest: "Brian Chesky"
source_url: "https://www.lennysnewsletter.com/p/brian-chesky"
publication_date: "2023-11-02"
topics:
  - "Product Management"
  - "Design"
  - "Culture"
---

# Brian Chesky on Designing Airbnb's Product Culture

**Lenny Rachitsky:** Welcome to the podcast. Today I'm joined by Brian Chesky...
```

### 2. JSON Format (`.json`)
Structured JSON transcript export:

```json
{
  "episode_id": "ep-120",
  "episode_title": "Brian Chesky on Designing Airbnb's Product Culture",
  "guest": "Brian Chesky",
  "source_url": "https://www.lennysnewsletter.com/p/brian-chesky",
  "publication_date": "2023-11-02",
  "topics": ["Product Management", "Design", "Culture"],
  "transcript": "Lenny Rachitsky: Welcome to the podcast...\n\nBrian Chesky: Thanks Lenny...",
  "metadata": {
    "duration_minutes": 78,
    "season": 2
  }
}
```

## Running Ingestion

To ingest all transcripts in this folder into PostgreSQL + pgvector:

```bash
# Dry run to validate transcripts, clean, and preview chunks without writing to DB:
python3 -m backend.retrieval.ingest --dry-run

# Ingest into PostgreSQL database with pgvector:
python3 -m backend.retrieval.ingest --db-url "postgresql://postgres:postgres@localhost:5432/lenny_growth"

# Force re-ingestion and overwrite existing chunks:
python3 -m backend.retrieval.ingest --force --chunk-size 500 --overlap 50
```
