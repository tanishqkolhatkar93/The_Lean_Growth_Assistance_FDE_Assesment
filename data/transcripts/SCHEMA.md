# Transcript Document Schema & Guidelines

## Preserved Fields

Every processed transcript document and retrieved chunk guarantees the preservation of the following core schema:

| Field | Type | Description |
| :--- | :--- | :--- |
| `document_id` | `VARCHAR(64)` | Deterministic SHA-256 derived identifier for the parent episode |
| `episode_id` | `VARCHAR(64)` | Canonical episode identifier (e.g. `ep-042` or slug) |
| `episode_title` | `TEXT` | Full title of the episode |
| `guest` | `VARCHAR(255)` | Guest name(s) featured on the episode |
| `source_url` | `TEXT` | Authentic URL to Lenny's Newsletter / YouTube episode |
| `chunk_index` | `INT` | 0-indexed sequence position of the chunk in the episode |
| `content` | `TEXT` | Cleaned dialogue content retaining speaker context |
| `token_count` | `INT` | Word/token count for retrieval window budgeting |
| `embedding` | `vector(1536)` | High-dimensional dense vector representation |
| `metadata` | `JSONB` | Additional extracted attributes (topics, dates, timestamps, speakers) |
| `content_hash` | `VARCHAR(64)` | Hash for idempotency checks and deduplication |

## Anti-Fabrication Requirements
1. **Never fabricate transcripts**: Raw text must come strictly from official source audio/transcripts.
2. **Never fabricate source URLs**: URLs must point to valid Lenny's Newsletter (`lennysnewsletter.com/p/...`) or verified podcast platforms.
3. **Deterministic ID**: `document_id` is derived deterministically from the canonical `episode_id` to prevent duplicate document insertion.
