"""
Ingestion Pipeline: Coordinates Loader -> Cleaner -> Metadata -> Chunker -> Embedder -> Database.
"""
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from backend.db.connection import get_db_connection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.models.models import IngestionResult, TranscriptChunk, TranscriptDocument
from backend.retrieval.chunker import TranscriptChunker
from backend.retrieval.cleaner import TranscriptCleaner
from backend.retrieval.embedder import BaseEmbedder, get_embedder
from backend.retrieval.loader import TranscriptLoader
from backend.retrieval.metadata import MetadataExtractor

logger = logging.getLogger("backend.retrieval.pipeline")


class IngestionPipeline:
    """
    Complete idempotent ingestion pipeline for Lenny's Podcast Transcripts.
    """

    def __init__(
        self,
        data_dir: str = "data/transcripts",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        embedder: Optional[BaseEmbedder] = None,
        repository: Optional[TranscriptRepository] = None,
        force_reingest: bool = False,
        dry_run: bool = False
    ):
        self.data_dir = data_dir
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.force_reingest = force_reingest
        self.dry_run = dry_run

        self.loader = TranscriptLoader(data_dir=data_dir)
        self.cleaner = TranscriptCleaner()
        self.chunker = TranscriptChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        self.embedder = embedder or get_embedder()
        self.repository = repository or TranscriptRepository()

    def run(self) -> IngestionResult:
        """
        Executes the ingestion pipeline.
        """
        start_time = time.time()
        run_id = f"run_{int(start_time)}_{uuid.uuid4().hex[:8]}"
        result = IngestionResult()

        logger.info(f"Starting Ingestion Pipeline [{run_id}] (dry_run={self.dry_run}, force={self.force_reingest})")
        logger.info(f"Config: data_dir='{self.data_dir}', chunk_size={self.chunk_size}, overlap={self.chunk_overlap}")

        if not self.dry_run:
            try:
                apply_migrations(self.repository.db)
            except Exception as e:
                logger.error(f"Migration check failed: {e}")
                result.errors.append(f"Migration error: {e}")

        # 1. Discover and load files
        raw_docs = list(self.loader.load_all())
        result.total_files_found = len(raw_docs)

        if not raw_docs:
            logger.info("No transcript files found in transcript directory.")
            result.duration_seconds = time.time() - start_time
            return result

        logger.info(f"Discovered {len(raw_docs)} transcript files to process.")

        # 2. Process each transcript document
        for idx, item in enumerate(raw_docs, 1):
            ep_id = item.get("episode_id", f"ep_{idx}")
            guest = item.get("guest", "Lenny Guest")
            title = item.get("episode_title", f"Episode with {guest}")
            url = item.get("source_url", "")
            raw_text = item.get("raw_content", "")
            extra_meta = item.get("extra_metadata", {})

            logger.info(f"[{idx}/{len(raw_docs)}] Processing episode: '{ep_id}' ({guest})")

            # Check for empty transcript
            if not raw_text or not raw_text.strip():
                logger.warning(f"Skipping empty transcript for episode '{ep_id}'")
                result.documents_skipped += 1
                continue

            try:
                # 3. Clean
                cleaned_text = self.cleaner.clean(raw_text)
                if not cleaned_text:
                    logger.warning(f"Cleaning produced empty text for episode '{ep_id}'; skipping.")
                    result.documents_skipped += 1
                    continue

                # 4. Extract metadata & compute hash
                bundle = MetadataExtractor.create_metadata_bundle(
                    episode_id=ep_id,
                    episode_title=title,
                    guest=guest,
                    source_url=url,
                    raw_text=raw_text,
                    cleaned_text=cleaned_text,
                    extra_fields=extra_meta
                )

                doc = TranscriptDocument(
                    document_id=bundle["document_id"],
                    episode_id=bundle["episode_id"],
                    episode_title=bundle["episode_title"],
                    guest=bundle["guest"],
                    source_url=bundle["source_url"],
                    raw_content=raw_text,
                    cleaned_content=cleaned_text,
                    content_hash=bundle["content_hash"],
                    metadata=bundle["metadata"]
                )

                # 5. Idempotency Check
                if not self.force_reingest and not self.dry_run:
                    existing = self.repository.get_document_by_id(doc.document_id)
                    if existing and existing.content_hash == doc.content_hash:
                        logger.info(f"Episode '{ep_id}' already ingested with identical content hash; skipping.")
                        result.documents_skipped += 1
                        continue

                # 6. Chunking
                chunks = self.chunker.chunk_document(doc)
                result.chunks_created += len(chunks)
                logger.info(f"Generated {len(chunks)} chunks for episode '{ep_id}'.")

                if not chunks:
                    result.documents_skipped += 1
                    continue

                # 7. Embedding Generation
                logger.info(f"Generating vector embeddings for {len(chunks)} chunks using {type(self.embedder).__name__}...")
                chunk_texts = [c.content for c in chunks]
                embeddings = self.embedder.embed_batch(chunk_texts)

                for chunk, emb in zip(chunks, embeddings):
                    chunk.embedding = emb

                # 8. Persist to Database
                if not self.dry_run:
                    self.repository.upsert_document(doc)
                    inserted_cnt = self.repository.insert_chunks(chunks)
                    result.chunks_indexed += inserted_cnt
                    result.documents_processed += 1
                    logger.info(f"Successfully saved and indexed {inserted_cnt} chunks for '{ep_id}'.")
                else:
                    logger.info(f"[DRY RUN] Would index {len(chunks)} chunks for '{ep_id}'.")
                    result.documents_processed += 1
                    result.chunks_indexed += len(chunks)

            except Exception as e:
                err_msg = f"Failed to ingest episode '{ep_id}': {e}"
                logger.error(err_msg, exc_info=True)
                result.documents_failed += 1
                result.errors.append(err_msg)

        result.duration_seconds = time.time() - start_time

        if not self.dry_run:
            status = "completed" if not result.errors else "completed_with_errors"
            try:
                self.repository.record_ingestion_run(
                    run_id=run_id,
                    status=status,
                    files_found=result.total_files_found,
                    docs_proc=result.documents_processed,
                    docs_skip=result.documents_skipped,
                    docs_fail=result.documents_failed,
                    chunks_idx=result.chunks_indexed,
                    errors=result.errors,
                    duration=result.duration_seconds
                )
            except Exception as e:
                logger.error(f"Failed to record ingestion run audit log: {e}")

        logger.info(
            f"Ingestion Finished in {result.duration_seconds:.2f}s: "
            f"{result.documents_processed} processed, {result.documents_skipped} skipped, "
            f"{result.documents_failed} failed, {result.chunks_indexed} chunks indexed."
        )

        return result
