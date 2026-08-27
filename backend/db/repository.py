"""
Data Access Repository for Transcripts, Chunks, and Vector Retrieval.
"""
import json
import logging
import math
from typing import Any, Dict, List, Optional
from backend.db.connection import DatabaseConnection, get_db_connection
from backend.models.models import (
    TranscriptDocument,
    TranscriptChunk,
    SearchResult,
    UserRecord,
    SessionRecord,
    MessageRecord,
    ArtifactRecord,
)


logger = logging.getLogger("backend.db.repository")


class TranscriptRepository:
    def __init__(self, db: Optional[DatabaseConnection] = None):
        self.db = db or get_db_connection()

    def get_document_by_id(self, document_id: str) -> Optional[TranscriptDocument]:
        query = "SELECT * FROM transcript_documents WHERE document_id = ?;" if not self.db.is_postgres else "SELECT * FROM transcript_documents WHERE document_id = %s;"
        row = self.db.fetchone(query, (document_id,))
        if not row:
            return None
        return self._row_to_doc(row)

    def get_document_by_episode_id(self, episode_id: str) -> Optional[TranscriptDocument]:
        query = "SELECT * FROM transcript_documents WHERE episode_id = ?;" if not self.db.is_postgres else "SELECT * FROM transcript_documents WHERE episode_id = %s;"
        row = self.db.fetchone(query, (episode_id,))
        if not row:
            return None
        return self._row_to_doc(row)

    def get_document_by_hash(self, content_hash: str) -> Optional[TranscriptDocument]:
        query = "SELECT * FROM transcript_documents WHERE content_hash = ?;" if not self.db.is_postgres else "SELECT * FROM transcript_documents WHERE content_hash = %s;"
        row = self.db.fetchone(query, (content_hash,))
        if not row:
            return None
        return self._row_to_doc(row)

    def upsert_document(self, doc: TranscriptDocument) -> bool:
        """
        Idempotently inserts or updates a transcript document.
        """
        meta_json = json.dumps(doc.metadata) if isinstance(doc.metadata, dict) else str(doc.metadata)
        if self.db.is_postgres:
            query = """
            INSERT INTO transcript_documents (
                document_id, episode_id, episode_title, guest, source_url,
                raw_content, cleaned_content, content_hash, metadata, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP)
            ON CONFLICT (document_id) DO UPDATE SET
                episode_id = EXCLUDED.episode_id,
                episode_title = EXCLUDED.episode_title,
                guest = EXCLUDED.guest,
                source_url = EXCLUDED.source_url,
                raw_content = EXCLUDED.raw_content,
                cleaned_content = EXCLUDED.cleaned_content,
                content_hash = EXCLUDED.content_hash,
                metadata = EXCLUDED.metadata,
                updated_at = CURRENT_TIMESTAMP;
            """
            self.db.execute(query, (
                doc.document_id, doc.episode_id, doc.episode_title, doc.guest, doc.source_url,
                doc.raw_content, doc.cleaned_content, doc.content_hash, meta_json
            ))
        else:
            query = """
            INSERT INTO transcript_documents (
                document_id, episode_id, episode_title, guest, source_url,
                raw_content, cleaned_content, content_hash, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (document_id) DO UPDATE SET
                episode_id = excluded.episode_id,
                episode_title = excluded.episode_title,
                guest = excluded.guest,
                source_url = excluded.source_url,
                raw_content = excluded.raw_content,
                cleaned_content = excluded.cleaned_content,
                content_hash = excluded.content_hash,
                metadata = excluded.metadata;
            """
            self.db.execute(query, (
                doc.document_id, doc.episode_id, doc.episode_title, doc.guest, doc.source_url,
                doc.raw_content, doc.cleaned_content, doc.content_hash, meta_json
            ))
        return True

    def delete_chunks_for_document(self, document_id: str):
        query = "DELETE FROM transcript_chunks WHERE document_id = ?;" if not self.db.is_postgres else "DELETE FROM transcript_chunks WHERE document_id = %s;"
        self.db.execute(query, (document_id,))

    def insert_chunks(self, chunks: List[TranscriptChunk]) -> int:
        """
        Batch inserts chunks with metadata and vector embeddings.
        """
        if not chunks:
            return 0

        # Delete existing chunks for these documents first to maintain clean idempotent state
        doc_ids = list({c.document_id for c in chunks})
        for doc_id in doc_ids:
            self.delete_chunks_for_document(doc_id)

        params_list = []
        for c in chunks:
            meta_json = json.dumps(c.metadata) if isinstance(c.metadata, dict) else str(c.metadata)
            embedding_val = c.embedding
            if not self.db.is_postgres and isinstance(embedding_val, list):
                embedding_val = json.dumps(embedding_val)

            params_list.append((
                c.chunk_id,
                c.document_id,
                c.episode_id,
                c.episode_title,
                c.guest,
                c.source_url,
                c.chunk_index,
                c.content,
                c.token_count,
                embedding_val,
                meta_json,
                c.content_hash
            ))

        if self.db.is_postgres:
            query = """
            INSERT INTO transcript_chunks (
                chunk_id, document_id, episode_id, episode_title, guest, source_url,
                chunk_index, content, token_count, embedding, metadata, content_hash
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
            ON CONFLICT (document_id, chunk_index) DO UPDATE SET
                content = EXCLUDED.content,
                token_count = EXCLUDED.token_count,
                embedding = EXCLUDED.embedding,
                metadata = EXCLUDED.metadata,
                content_hash = EXCLUDED.content_hash;
            """
            self.db.executemany(query, params_list)
        else:
            query = """
            INSERT INTO transcript_chunks (
                chunk_id, document_id, episode_id, episode_title, guest, source_url,
                chunk_index, content, token_count, embedding, metadata, content_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (document_id, chunk_index) DO UPDATE SET
                content = excluded.content,
                token_count = excluded.token_count,
                embedding = excluded.embedding,
                metadata = excluded.metadata,
                content_hash = excluded.content_hash;
            """
            self.db.executemany(query, params_list)

        return len(chunks)

    def search_similar(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        guest_filter: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Retrieves top_k chunks matching query embedding using cosine similarity.
        """
        results: List[SearchResult] = []

        if self.db.is_postgres:
            # pgvector cosine distance operator <=> (distance = 1 - cosine_similarity)
            filter_clause = "WHERE guest = %s" if guest_filter else ""
            query = f"""
            SELECT 
                chunk_id, document_id, episode_id, episode_title, guest, source_url,
                chunk_index, content, metadata,
                1 - (embedding <=> %s::vector) AS similarity_score
            FROM transcript_chunks
            {filter_clause}
            ORDER BY embedding <=> %s::vector ASC
            LIMIT %s;
            """
            params = [query_embedding]
            if guest_filter:
                params.append(guest_filter)
            params.extend([query_embedding, top_k])

            rows = self.db.fetchall(query, tuple(params))
            for r in rows:
                meta = r.get("metadata")
                if isinstance(meta, str):
                    meta = json.loads(meta)
                results.append(SearchResult(
                    chunk_id=r["chunk_id"],
                    document_id=r["document_id"],
                    episode_id=r["episode_id"],
                    episode_title=r["episode_title"],
                    guest=r["guest"],
                    source_url=r["source_url"],
                    chunk_index=r["chunk_index"],
                    content=r["content"],
                    similarity_score=float(r.get("similarity_score", 0.0)),
                    metadata=meta or {}
                ))
        else:
            # SQLite fallback: calculate cosine similarity in Python
            query = "SELECT * FROM transcript_chunks" + (" WHERE guest = ?" if guest_filter else "")
            params = (guest_filter,) if guest_filter else ()
            rows = self.db.fetchall(query, params)

            scored_rows = []
            for r in rows:
                emb_raw = r.get("embedding")
                if not emb_raw:
                    continue
                emb = json.loads(emb_raw) if isinstance(emb_raw, str) else emb_raw
                sim = self._cosine_similarity(query_embedding, emb)
                scored_rows.append((sim, r))

            scored_rows.sort(key=lambda x: x[0], reverse=True)
            for sim, r in scored_rows[:top_k]:
                meta = r.get("metadata")
                if isinstance(meta, str):
                    meta = json.loads(meta)
                results.append(SearchResult(
                    chunk_id=r["chunk_id"],
                    document_id=r["document_id"],
                    episode_id=r["episode_id"],
                    episode_title=r["episode_title"],
                    guest=r["guest"],
                    source_url=r["source_url"],
                    chunk_index=r["chunk_index"],
                    content=r["content"],
                    similarity_score=float(sim),
                    metadata=meta or {}
                ))

        return results

    def count_documents(self) -> int:
        row = self.db.fetchone("SELECT COUNT(*) as cnt FROM transcript_documents;")
        return int(row["cnt"]) if row else 0

    def count_chunks(self) -> int:
        row = self.db.fetchone("SELECT COUNT(*) as cnt FROM transcript_chunks;")
        return int(row["cnt"]) if row else 0

    def record_ingestion_run(self, run_id: str, status: str, files_found: int, docs_proc: int, docs_skip: int, docs_fail: int, chunks_idx: int, errors: List[str], duration: float):
        err_json = json.dumps(errors)
        if self.db.is_postgres:
            query = """
            INSERT INTO ingestion_runs (run_id, status, files_found, documents_processed, documents_skipped, documents_failed, chunks_indexed, errors, duration_seconds, completed_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, CURRENT_TIMESTAMP);
            """
            self.db.execute(query, (run_id, status, files_found, docs_proc, docs_skip, docs_fail, chunks_idx, err_json, duration))
        else:
            query = """
            INSERT INTO ingestion_runs (run_id, status, files_found, documents_processed, documents_skipped, documents_failed, chunks_indexed, errors, duration_seconds, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'));
            """
            self.db.execute(query, (run_id, status, files_found, docs_proc, docs_skip, docs_fail, chunks_idx, err_json, duration))

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    @staticmethod
    def _row_to_doc(row: Dict[str, Any]) -> TranscriptDocument:
        meta = row.get("metadata")
        if isinstance(meta, str):
            meta = json.loads(meta)
        return TranscriptDocument(
            document_id=row["document_id"],
            episode_id=row["episode_id"],
            episode_title=row["episode_title"],
            guest=row["guest"],
            source_url=row["source_url"],
            raw_content=row["raw_content"],
            cleaned_content=row.get("cleaned_content", ""),
            content_hash=row.get("content_hash", ""),
            metadata=meta or {},
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    # -------------------------------------------------------------------------
    # User, Session, and Message Persistence
    # -------------------------------------------------------------------------

    def get_or_create_user(self, user_id: str, email: str = "guest@lennygrowth.com", metadata: Optional[Dict[str, Any]] = None) -> UserRecord:
        meta_json = json.dumps(metadata or {})
        q_check = "SELECT * FROM users WHERE user_id = ?;" if not self.db.is_postgres else "SELECT * FROM users WHERE user_id = %s;"
        row = self.db.fetchone(q_check, (user_id,))
        if row:
            meta = row.get("metadata")
            if isinstance(meta, str):
                meta = json.loads(meta)
            return UserRecord(
                user_id=row["user_id"],
                email=row["email"],
                metadata=meta or {},
                created_at=str(row.get("created_at")),
            )

        if self.db.is_postgres:
            q_ins = """
            INSERT INTO users (user_id, email, metadata, created_at)
            VALUES (%s, %s, %s::jsonb, CURRENT_TIMESTAMP)
            ON CONFLICT (user_id) DO NOTHING;
            """
            self.db.execute(q_ins, (user_id, email, meta_json))
        else:
            q_ins = """
            INSERT OR IGNORE INTO users (user_id, email, metadata, created_at)
            VALUES (?, ?, ?, datetime('now'));
            """
            self.db.execute(q_ins, (user_id, email, meta_json))

        return UserRecord(user_id=user_id, email=email, metadata=metadata or {})

    def create_session(self, session_id: str, title: str = "New Growth Chat", user_id: Optional[str] = None) -> SessionRecord:
        """
        Creates a new conversation session.
        """
        if user_id:
            self.get_or_create_user(user_id)

        if self.db.is_postgres:
            query = """
            INSERT INTO sessions (session_id, user_id, title, created_at, updated_at)
            VALUES (%s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT (session_id) DO UPDATE SET title = EXCLUDED.title, updated_at = CURRENT_TIMESTAMP;
            """
            self.db.execute(query, (session_id, user_id, title))
        else:
            query = """
            INSERT INTO sessions (session_id, user_id, title, created_at, updated_at)
            VALUES (?, ?, ?, datetime('now'), datetime('now'))
            ON CONFLICT (session_id) DO UPDATE SET title = excluded.title, updated_at = datetime('now');
            """
            self.db.execute(query, (session_id, user_id, title))

        return self.get_session(session_id) or SessionRecord(session_id=session_id, title=title, user_id=user_id)

    def get_sessions(self, user_id: Optional[str] = None) -> List[SessionRecord]:
        """
        Retrieves all sessions with message counts and recent preview snippets, ordered by updated_at DESC.
        """
        if self.db.is_postgres:
            filter_clause = "WHERE s.user_id = %s" if user_id else ""
            query = f"""
            SELECT 
                s.session_id, s.user_id, s.title, s.created_at, s.updated_at,
                COUNT(m.message_id) AS message_count,
                COALESCE((
                    SELECT content FROM messages 
                    WHERE session_id = s.session_id 
                    ORDER BY created_at DESC LIMIT 1
                ), '') AS preview_text
            FROM sessions s
            LEFT JOIN messages m ON s.session_id = m.session_id
            {filter_clause}
            GROUP BY s.session_id, s.user_id, s.title, s.created_at, s.updated_at
            ORDER BY s.updated_at DESC;
            """
            params = (user_id,) if user_id else ()
        else:
            filter_clause = "WHERE s.user_id = ?" if user_id else ""
            query = f"""
            SELECT 
                s.session_id, s.user_id, s.title, s.created_at, s.updated_at,
                COUNT(m.message_id) AS message_count,
                COALESCE((
                    SELECT content FROM messages 
                    WHERE session_id = s.session_id 
                    ORDER BY created_at DESC LIMIT 1
                ), '') AS preview_text
            FROM sessions s
            LEFT JOIN messages m ON s.session_id = m.session_id
            {filter_clause}
            GROUP BY s.session_id, s.user_id, s.title, s.created_at, s.updated_at
            ORDER BY s.updated_at DESC;
            """
            params = (user_id,) if user_id else ()

        rows = self.db.fetchall(query, params)
        sessions = []
        for r in rows:
            preview = r.get("preview_text", "")
            if len(preview) > 90:
                preview = f"{preview[:87]}..."
            sessions.append(SessionRecord(
                session_id=r["session_id"],
                title=r["title"],
                user_id=r.get("user_id"),
                created_at=str(r.get("created_at")),
                updated_at=str(r.get("updated_at")),
                message_count=int(r.get("message_count", 0)),
                preview_text=preview,
            ))
        return sessions

    def get_session(self, session_id: str) -> Optional[SessionRecord]:
        """
        Retrieves a single session by session_id.
        """
        if self.db.is_postgres:
            query = """
            SELECT 
                s.session_id, s.user_id, s.title, s.created_at, s.updated_at,
                COUNT(m.message_id) AS message_count,
                COALESCE((
                    SELECT content FROM messages 
                    WHERE session_id = s.session_id 
                    ORDER BY created_at DESC LIMIT 1
                ), '') AS preview_text
            FROM sessions s
            LEFT JOIN messages m ON s.session_id = m.session_id
            WHERE s.session_id = %s
            GROUP BY s.session_id, s.user_id, s.title, s.created_at, s.updated_at;
            """
            row = self.db.fetchone(query, (session_id,))
        else:
            query = """
            SELECT 
                s.session_id, s.user_id, s.title, s.created_at, s.updated_at,
                COUNT(m.message_id) AS message_count,
                COALESCE((
                    SELECT content FROM messages 
                    WHERE session_id = s.session_id 
                    ORDER BY created_at DESC LIMIT 1
                ), '') AS preview_text
            FROM sessions s
            LEFT JOIN messages m ON s.session_id = m.session_id
            WHERE s.session_id = ?
            GROUP BY s.session_id, s.user_id, s.title, s.created_at, s.updated_at;
            """
            row = self.db.fetchone(query, (session_id,))

        if not row:
            return None

        preview = row.get("preview_text", "")
        if len(preview) > 90:
            preview = f"{preview[:87]}..."

        return SessionRecord(
            session_id=row["session_id"],
            title=row["title"],
            user_id=row.get("user_id"),
            created_at=str(row.get("created_at")),
            updated_at=str(row.get("updated_at")),
            message_count=int(row.get("message_count", 0)),
            preview_text=preview,
        )

    def update_session_title(self, session_id: str, title: str):
        if self.db.is_postgres:
            query = "UPDATE sessions SET title = %s, updated_at = CURRENT_TIMESTAMP WHERE session_id = %s;"
        else:
            query = "UPDATE sessions SET title = ?, updated_at = datetime('now') WHERE session_id = ?;"
        self.db.execute(query, (title, session_id))

    def delete_session(self, session_id: str) -> bool:
        if self.db.is_postgres:
            self.db.execute("DELETE FROM artifacts WHERE session_id = %s;", (session_id,))
            self.db.execute("DELETE FROM messages WHERE session_id = %s;", (session_id,))
            self.db.execute("DELETE FROM sessions WHERE session_id = %s;", (session_id,))
        else:
            self.db.execute("DELETE FROM artifacts WHERE session_id = ?;", (session_id,))
            self.db.execute("DELETE FROM messages WHERE session_id = ?;", (session_id,))
            self.db.execute("DELETE FROM sessions WHERE session_id = ?;", (session_id,))
        return True

    def create_message(
        self,
        message_id: str,
        session_id: str,
        role: str,
        content: str,
        sources: Optional[List[Dict[str, Any]]] = None,
        route: str = "qa",
        model: Optional[str] = None,
        artifact_type: Optional[str] = None,
        grounded: bool = True,
        latency_ms: int = 0,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[str] = None,
    ) -> MessageRecord:
        """
        Persists a user or assistant message to a session. Ensures strict session isolation.
        """
        # Ensure parent session exists
        session = self.get_session(session_id)
        if not session:
            self.create_session(session_id=session_id, title=content[:40] if content else "New Chat")

        sources_json = json.dumps(sources or [])
        meta_json = json.dumps(metadata or {})
        grounded_int = 1 if grounded else 0

        if self.db.is_postgres:
            if created_at:
                query = """
                INSERT INTO messages (
                    message_id, session_id, role, content, sources, route,
                    model, artifact_type, grounded, latency_ms, metadata, created_at
                ) VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s::jsonb, %s);
                """
                params = (message_id, session_id, role, content, sources_json, route, model, artifact_type, grounded, latency_ms, meta_json, created_at)
            else:
                query = """
                INSERT INTO messages (
                    message_id, session_id, role, content, sources, route,
                    model, artifact_type, grounded, latency_ms, metadata, created_at
                ) VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP);
                """
                params = (message_id, session_id, role, content, sources_json, route, model, artifact_type, grounded, latency_ms, meta_json)

            self.db.execute(query, params)
            # Touch session updated_at
            self.db.execute("UPDATE sessions SET updated_at = CURRENT_TIMESTAMP WHERE session_id = %s;", (session_id,))
        else:
            if created_at:
                query = """
                INSERT INTO messages (
                    message_id, session_id, role, content, sources, route,
                    model, artifact_type, grounded, latency_ms, metadata, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """
                params = (message_id, session_id, role, content, sources_json, route, model, artifact_type, grounded_int, latency_ms, meta_json, created_at)
            else:
                query = """
                INSERT INTO messages (
                    message_id, session_id, role, content, sources, route,
                    model, artifact_type, grounded, latency_ms, metadata, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'));
                """
                params = (message_id, session_id, role, content, sources_json, route, model, artifact_type, grounded_int, latency_ms, meta_json)

            self.db.execute(query, params)
            # Touch session updated_at
            self.db.execute("UPDATE sessions SET updated_at = datetime('now') WHERE session_id = ?;", (session_id,))

        return MessageRecord(
            message_id=message_id,
            session_id=session_id,
            role=role,
            content=content,
            sources=sources or [],
            route=route,
            model=model,
            artifact_type=artifact_type,
            grounded=grounded,
            latency_ms=latency_ms,
            metadata=metadata or {},
            created_at=created_at,
        )

    def get_messages_by_session_id(self, session_id: str) -> List[MessageRecord]:
        """
        Retrieves all messages for a specific session ID, preserving strict session isolation.
        """
        if self.db.is_postgres:
            query = "SELECT * FROM messages WHERE session_id = %s ORDER BY created_at ASC;"
            rows = self.db.fetchall(query, (session_id,))
        else:
            query = "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC;"
            rows = self.db.fetchall(query, (session_id,))

        messages = []
        for r in rows:
            srcs = r.get("sources")
            if isinstance(srcs, str):
                try:
                    srcs = json.loads(srcs)
                except Exception:
                    srcs = []
            meta = r.get("metadata")
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except Exception:
                    meta = {}

            messages.append(MessageRecord(
                message_id=r["message_id"],
                session_id=r["session_id"],
                role=r["role"],
                content=r["content"],
                sources=srcs or [],
                route=r.get("route", "qa"),
                model=r.get("model"),
                artifact_type=r.get("artifact_type"),
                grounded=bool(r.get("grounded", 1)),
                latency_ms=int(r.get("latency_ms", 0)),
                metadata=meta or {},
                created_at=str(r.get("created_at")),
            ))
        return messages

    def create_artifact(
        self,
        artifact_id: str,
        session_id: str,
        message_id: str,
        artifact_type: str,
        content: str,
        created_at: Optional[str] = None,
    ) -> ArtifactRecord:
        """
        Persists a newly generated artifact (Markdown or HTML).
        """
        # Ensure parent session exists
        session = self.get_session(session_id)
        if not session:
            self.create_session(session_id=session_id, title="Artifact Session")

        if self.db.is_postgres:
            if created_at:
                query = """
                INSERT INTO artifacts (artifact_id, session_id, message_id, type, content, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (artifact_id) DO UPDATE SET content = EXCLUDED.content, type = EXCLUDED.type;
                """
                params = (artifact_id, session_id, message_id, artifact_type, content, created_at)
            else:
                query = """
                INSERT INTO artifacts (artifact_id, session_id, message_id, type, content)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (artifact_id) DO UPDATE SET content = EXCLUDED.content, type = EXCLUDED.type;
                """
                params = (artifact_id, session_id, message_id, artifact_type, content)
            self.db.execute(query, params)
        else:
            if created_at:
                query = """
                INSERT OR REPLACE INTO artifacts (artifact_id, session_id, message_id, type, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """
                params = (artifact_id, session_id, message_id, artifact_type, content, created_at)
            else:
                query = """
                INSERT OR REPLACE INTO artifacts (artifact_id, session_id, message_id, type, content)
                VALUES (?, ?, ?, ?, ?);
                """
                params = (artifact_id, session_id, message_id, artifact_type, content)
            self.db.execute(query, params)

        return ArtifactRecord(
            artifact_id=artifact_id,
            session_id=session_id,
            message_id=message_id,
            type=artifact_type,
            content=content,
            created_at=created_at,
        )

    def get_artifact(self, artifact_id: str) -> Optional[ArtifactRecord]:
        """
        Retrieves a single artifact by artifact_id.
        """
        if self.db.is_postgres:
            query = "SELECT * FROM artifacts WHERE artifact_id = %s;"
            row = self.db.fetchone(query, (artifact_id,))
        else:
            query = "SELECT * FROM artifacts WHERE artifact_id = ?;"
            row = self.db.fetchone(query, (artifact_id,))

        if not row:
            return None

        return ArtifactRecord(
            artifact_id=row["artifact_id"],
            session_id=row["session_id"],
            message_id=row["message_id"],
            type=row["type"],
            content=row["content"],
            created_at=str(row.get("created_at")),
        )

    def get_artifacts_by_session_id(self, session_id: str) -> List[ArtifactRecord]:
        """
        Retrieves all artifacts belonging to a specific session.
        """
        if self.db.is_postgres:
            query = "SELECT * FROM artifacts WHERE session_id = %s ORDER BY created_at ASC;"
            rows = self.db.fetchall(query, (session_id,))
        else:
            query = "SELECT * FROM artifacts WHERE session_id = ? ORDER BY created_at ASC;"
            rows = self.db.fetchall(query, (session_id,))

        return [
            ArtifactRecord(
                artifact_id=r["artifact_id"],
                session_id=r["session_id"],
                message_id=r["message_id"],
                type=r["type"],
                content=r["content"],
                created_at=str(r.get("created_at")),
            )
            for r in rows
        ]

    def get_artifact_by_message_id(self, message_id: str) -> Optional[ArtifactRecord]:
        """
        Retrieves an artifact generated by a specific message ID.
        """
        if self.db.is_postgres:
            query = "SELECT * FROM artifacts WHERE message_id = %s LIMIT 1;"
            row = self.db.fetchone(query, (message_id,))
        else:
            query = "SELECT * FROM artifacts WHERE message_id = ? LIMIT 1;"
            row = self.db.fetchone(query, (message_id,))

        if not row:
            return None

        return ArtifactRecord(
            artifact_id=row["artifact_id"],
            session_id=row["session_id"],
            message_id=row["message_id"],
            type=row["type"],
            content=row["content"],
            created_at=str(row.get("created_at")),
        )

