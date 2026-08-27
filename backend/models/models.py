"""
Data models and entities for Lenny Podcast transcripts and knowledge chunks.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import json


class IngestionStatus(str, Enum):
    PENDING = "pending"
    PROCESSED = "processed"
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass
class TranscriptDocument:
    """
    Represents an entire ingested podcast transcript episode.
    """
    document_id: str
    episode_id: str
    episode_title: str
    guest: str
    source_url: str
    raw_content: str
    cleaned_content: str = ""
    content_hash: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "episode_id": self.episode_id,
            "episode_title": self.episode_title,
            "guest": self.guest,
            "source_url": self.source_url,
            "raw_content": self.raw_content,
            "cleaned_content": self.cleaned_content,
            "content_hash": self.content_hash,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else self.updated_at,
        }


@dataclass
class TranscriptChunk:
    """
    Represents a discrete semantic chunk of a podcast transcript.
    Preserves all parent episode metadata for source grounding and citation traceability.
    """
    chunk_id: str
    document_id: str
    episode_id: str
    episode_title: str
    guest: str
    source_url: str
    chunk_index: int
    content: str
    token_count: int
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    content_hash: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "episode_id": self.episode_id,
            "episode_title": self.episode_title,
            "guest": self.guest,
            "source_url": self.source_url,
            "chunk_index": self.chunk_index,
            "content": self.content,
            "token_count": self.token_count,
            "embedding": self.embedding,
            "metadata": self.metadata,
            "content_hash": self.content_hash,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
        }


@dataclass
class SearchResult:
    """
    Represents a retrieved transcript chunk with vector similarity score.
    """
    chunk_id: str
    document_id: str
    episode_id: str
    episode_title: str
    guest: str
    source_url: str
    chunk_index: int
    content: str
    similarity_score: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_source_citation(self) -> Dict[str, Any]:
        """Convert to the standard API source citation dict format."""
        return {
            "document_id": self.document_id,
            "episode_title": self.episode_title,
            "guest": self.guest,
            "source_url": self.source_url,
            "relevance": round(self.similarity_score, 2),
        }


@dataclass
class SourceCitation:
    """
    Standard source citation structure matching the grounded API response schema.
    """
    document_id: str
    episode_title: str
    guest: str
    source_url: str
    relevance: float
    chunk_id: Optional[str] = None
    chunk_index: Optional[int] = None
    content_snippet: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "document_id": self.document_id,
            "episode_title": self.episode_title,
            "guest": self.guest,
            "source_url": self.source_url,
            "relevance": round(self.relevance, 2),
        }
        if self.chunk_id:
            res["chunk_id"] = self.chunk_id
        if self.content_snippet:
            res["content_snippet"] = self.content_snippet
        return res


@dataclass
class QAResponse:
    """
    Grounded Q&A response containing synthesized answer, cited sources, and groundedness indicator.
    """
    answer: str
    sources: List[Dict[str, Any]] = field(default_factory=list)
    grounded: bool = True
    query: Optional[str] = None
    model: Optional[str] = None
    retrieval_count: int = 0
    retrieval_latency_ms: float = 0.0
    llm_latency_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "answer": self.answer,
            "sources": self.sources,
            "grounded": self.grounded,
            "retrieval_count": self.retrieval_count,
            "retrieval_latency_ms": self.retrieval_latency_ms,
            "llm_latency_ms": self.llm_latency_ms,
        }


@dataclass
class IngestionResult:
    """
    Summary outcome of an ingestion run.
    """
    total_files_found: int = 0
    documents_processed: int = 0
    documents_skipped: int = 0
    documents_failed: int = 0
    chunks_created: int = 0
    chunks_indexed: int = 0
    errors: List[str] = field(default_factory=list)
    duration_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_files_found": self.total_files_found,
            "documents_processed": self.documents_processed,
            "documents_skipped": self.documents_skipped,
            "documents_failed": self.documents_failed,
            "chunks_created": self.chunks_created,
            "chunks_indexed": self.chunks_indexed,
            "errors": self.errors,
            "duration_seconds": round(self.duration_seconds, 2),
        }


@dataclass
class UserRecord:
    user_id: str
    email: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }


@dataclass
class SessionRecord:
    session_id: str
    title: str
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    message_count: int = 0
    preview_text: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.session_id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "message_count": self.message_count,
            "preview_text": self.preview_text,
        }


@dataclass
class MessageRecord:
    message_id: str
    session_id: str
    role: str  # 'user' | 'assistant' | 'system'
    content: str
    sources: List[Dict[str, Any]] = field(default_factory=list)
    route: str = "qa"
    model: Optional[str] = None
    artifact_type: Optional[str] = None
    grounded: bool = True
    latency_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.message_id,
            "message_id": self.message_id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "sources": self.sources,
            "route": self.route,
            "model": self.model,
            "artifact_type": self.artifact_type,
            "grounded": self.grounded,
            "latency_ms": self.latency_ms,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }


@dataclass
class ArtifactRecord:
    artifact_id: str
    session_id: str
    message_id: str
    type: str  # 'markdown' | 'html'
    content: str
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.artifact_id,
            "artifact_id": self.artifact_id,
            "session_id": self.session_id,
            "message_id": self.message_id,
            "type": self.type,
            "content": self.content,
            "created_at": self.created_at,
        }

