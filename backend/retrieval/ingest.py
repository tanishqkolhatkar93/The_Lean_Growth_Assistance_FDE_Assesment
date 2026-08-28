"""
Ingestion CLI Entrypoint: python -m backend.retrieval.ingest
"""
import argparse
import logging
import sys
from backend.db.connection import get_db_connection
from backend.db.repository import TranscriptRepository
from backend.retrieval.embedder import get_embedder
from backend.retrieval.pipeline import IngestionPipeline


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers = [handler]


def main():
    parser = argparse.ArgumentParser(
        description="Ingest Lenny's Podcast Transcripts into PostgreSQL + pgvector Knowledge Base.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="data/transcripts",
        help="Path to folder containing podcast transcript files (.md, .json, .txt)."
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=500,
        help="Target size per chunk in words/tokens."
    )
    parser.add_argument(
        "--overlap",
        type=int,
        default=50,
        help="Token/word overlap between consecutive chunks."
    )
    parser.add_argument(
        "--embedder",
        type=str,
        default="auto",
        choices=["auto", "gemini", "ollama", "deterministic"],
        help="Embedding provider for dense vector representations."
    )
    parser.add_argument(
        "--db-url",
        type=str,
        default=None,
        help="PostgreSQL connection string with pgvector extension."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse, clean, and chunk transcripts without persisting to the database."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-ingest and overwrite existing chunks even if content hash matches."
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable detailed debug logging."
    )

    args = parser.parse_args()
    setup_logging(verbose=args.verbose)

    logger = logging.getLogger("backend.retrieval.ingest")
    logger.info("=" * 60)
    logger.info(" Lenny's Growth Assistant — Transcript Ingestion Pipeline")
    logger.info("=" * 60)

    try:
        db = get_db_connection(database_url=args.db_url)
        embedder = get_embedder(args.embedder)
        repository = TranscriptRepository(db)

        pipeline = IngestionPipeline(
            data_dir=args.data_dir,
            chunk_size=args.chunk_size,
            chunk_overlap=args.overlap,
            embedder=embedder,
            repository=repository,
            force_reingest=args.force,
            dry_run=args.dry_run
        )

        result = pipeline.run()

        print("\n" + "=" * 60)
        print(" INGESTION RUN SUMMARY")
        print("=" * 60)
        print(f" Total files discovered:   {result.total_files_found}")
        print(f" Documents processed:       {result.documents_processed}")
        print(f" Documents skipped:         {result.documents_skipped}")
        print(f" Documents failed:          {result.documents_failed}")
        print(f" Total chunks generated:    {result.chunks_created}")
        print(f" Chunks indexed in DB:      {result.chunks_indexed}")
        print(f" Total duration:            {result.duration_seconds:.2f}s")
        if result.errors:
            print("\n Encountered Errors:")
            for err in result.errors:
                print(f"  - {err}")
        print("=" * 60 + "\n")

        if result.documents_failed > 0:
            sys.exit(1)

    except Exception as e:
        logger.error(f"Ingestion process terminated with fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
