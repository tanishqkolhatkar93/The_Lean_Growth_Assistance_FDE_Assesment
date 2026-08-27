-- Lenny Growth Assistant: Database Schema for PostgreSQL + pgvector
-- Migration 001: Initial Transcript Schema

-- Enable pgvector extension for high-performance vector search
CREATE EXTENSION IF NOT EXISTS vector;

-- Documents Table: Entire podcast episodes and metadata
CREATE TABLE IF NOT EXISTS transcript_documents (
    document_id VARCHAR(64) PRIMARY KEY,
    episode_id VARCHAR(64) NOT NULL UNIQUE,
    episode_title TEXT NOT NULL,
    guest VARCHAR(255) NOT NULL,
    source_url TEXT NOT NULL,
    raw_content TEXT NOT NULL,
    cleaned_content TEXT NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexing for document lookups and filtering
CREATE INDEX IF NOT EXISTS idx_transcript_docs_guest ON transcript_documents (guest);
CREATE INDEX IF NOT EXISTS idx_transcript_docs_hash ON transcript_documents (content_hash);
CREATE INDEX IF NOT EXISTS idx_transcript_docs_episode_id ON transcript_documents (episode_id);

-- Chunks Table: Segmented transcript passages with embeddings & preserved source context
CREATE TABLE IF NOT EXISTS transcript_chunks (
    chunk_id VARCHAR(96) PRIMARY KEY,
    document_id VARCHAR(64) NOT NULL REFERENCES transcript_documents(document_id) ON DELETE CASCADE,
    episode_id VARCHAR(64) NOT NULL,
    episode_title TEXT NOT NULL,
    guest VARCHAR(255) NOT NULL,
    source_url TEXT NOT NULL,
    chunk_index INT NOT NULL,
    content TEXT NOT NULL,
    token_count INT NOT NULL,
    embedding vector(1536),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    content_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_doc_chunk_index UNIQUE (document_id, chunk_index)
);

-- Indexes for chunk retrieval
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_doc_id ON transcript_chunks (document_id);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_guest ON transcript_chunks (guest);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_episode_id ON transcript_chunks (episode_id);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_hash ON transcript_chunks (content_hash);

-- HNSW Vector Index for sub-millisecond cosine similarity search
-- Note: Requires pgvector >= 0.5.0
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_embedding_hnsw 
ON transcript_chunks 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Ingestion Run Audit Logs Table
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id VARCHAR(64) PRIMARY KEY,
    status VARCHAR(32) NOT NULL,
    files_found INT NOT NULL DEFAULT 0,
    documents_processed INT NOT NULL DEFAULT 0,
    documents_skipped INT NOT NULL DEFAULT 0,
    documents_failed INT NOT NULL DEFAULT 0,
    chunks_indexed INT NOT NULL DEFAULT 0,
    errors JSONB DEFAULT '[]'::jsonb,
    duration_seconds NUMERIC(10, 2) DEFAULT 0.0,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Migration 002: Users, Sessions, and Messages Tables for Conversation Persistence

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(64) PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Sessions Table
CREATE TABLE IF NOT EXISTS sessions (
    session_id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) REFERENCES users(user_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_updated_at ON sessions (updated_at DESC);

-- Messages Table
CREATE TABLE IF NOT EXISTS messages (
    message_id VARCHAR(64) PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    role VARCHAR(32) NOT NULL,
    content TEXT NOT NULL,
    sources JSONB NOT NULL DEFAULT '[]'::jsonb,
    route VARCHAR(32) NOT NULL DEFAULT 'qa',
    model VARCHAR(64),
    artifact_type VARCHAR(64),
    grounded BOOLEAN NOT NULL DEFAULT TRUE,
    latency_ms INT DEFAULT 0,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages (session_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages (created_at ASC);

-- Artifacts Table (Phase 7)
CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id VARCHAR(64) PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    message_id VARCHAR(64) NOT NULL REFERENCES messages(message_id) ON DELETE CASCADE,
    type VARCHAR(32) NOT NULL, -- 'markdown' | 'html'
    content TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_artifacts_session_id ON artifacts (session_id);
CREATE INDEX IF NOT EXISTS idx_artifacts_message_id ON artifacts (message_id);

