"""
Database schema migrations for PostgreSQL + pgvector and SQLite fallback.
"""
import os
import logging
from typing import Optional
from backend.db.connection import DatabaseConnection, get_db_connection

logger = logging.getLogger("backend.db.migrations")

SQLITE_SCHEMA = """
-- SQLite fallback schema for local tests and standalone development
CREATE TABLE IF NOT EXISTS transcript_documents (
    document_id TEXT PRIMARY KEY,
    episode_id TEXT NOT NULL UNIQUE,
    episode_title TEXT NOT NULL,
    guest TEXT NOT NULL,
    source_url TEXT NOT NULL,
    raw_content TEXT NOT NULL,
    cleaned_content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_transcript_docs_guest ON transcript_documents (guest);
CREATE INDEX IF NOT EXISTS idx_transcript_docs_hash ON transcript_documents (content_hash);
CREATE INDEX IF NOT EXISTS idx_transcript_docs_episode_id ON transcript_documents (episode_id);

CREATE TABLE IF NOT EXISTS transcript_chunks (
    chunk_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES transcript_documents(document_id) ON DELETE CASCADE,
    episode_id TEXT NOT NULL,
    episode_title TEXT NOT NULL,
    guest TEXT NOT NULL,
    source_url TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER NOT NULL,
    embedding TEXT, -- JSON-encoded vector float array
    metadata TEXT NOT NULL DEFAULT '{}',
    content_hash TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    UNIQUE(document_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_transcript_chunks_doc_id ON transcript_chunks (document_id);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_guest ON transcript_chunks (guest);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_episode_id ON transcript_chunks (episode_id);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_hash ON transcript_chunks (content_hash);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    files_found INTEGER NOT NULL DEFAULT 0,
    documents_processed INTEGER NOT NULL DEFAULT 0,
    documents_skipped INTEGER NOT NULL DEFAULT 0,
    documents_failed INTEGER NOT NULL DEFAULT 0,
    chunks_indexed INTEGER NOT NULL DEFAULT 0,
    errors TEXT DEFAULT '[]',
    duration_seconds REAL DEFAULT 0.0,
    started_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);

-- Migration 002: Users, Sessions, and Messages Tables
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(user_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_updated_at ON sessions (updated_at DESC);

CREATE TABLE IF NOT EXISTS messages (
    message_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    sources TEXT NOT NULL DEFAULT '[]',
    route TEXT NOT NULL DEFAULT 'qa',
    model TEXT,
    artifact_type TEXT,
    grounded INTEGER NOT NULL DEFAULT 1,
    latency_ms INTEGER DEFAULT 0,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages (session_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages (created_at ASC);

CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    message_id TEXT NOT NULL REFERENCES messages(message_id) ON DELETE CASCADE,
    type TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_artifacts_session_id ON artifacts (session_id);
CREATE INDEX IF NOT EXISTS idx_artifacts_message_id ON artifacts (message_id);
"""


def apply_migrations(db: Optional[DatabaseConnection] = None) -> bool:
    """
    Applies the schema migrations to PostgreSQL or SQLite.
    Returns True upon success.
    """
    db_conn = db or get_db_connection()
    logger.info("Applying database migrations...")

    if db_conn.is_postgres:
        schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
        if not os.path.exists(schema_path):
            raise FileNotFoundError(f"Schema file not found at {schema_path}")
        with open(schema_path, "r", encoding="utf-8") as f:
            sql = f.read()

        # Execute statements in transaction
        for statement in sql.split(";"):
            stmt = statement.strip()
            if stmt:
                db_conn.execute(stmt)
        logger.info("PostgreSQL + pgvector schema migrations applied successfully.")
    else:
        for statement in SQLITE_SCHEMA.split(";"):
            stmt = statement.strip()
            if stmt:
                db_conn.execute(stmt)
        logger.info("SQLite schema migrations applied successfully.")

    return True
