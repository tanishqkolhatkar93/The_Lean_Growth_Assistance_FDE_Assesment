"""
Database access and schema management for PostgreSQL + pgvector.
"""
from backend.db.connection import get_db_connection, DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository

__all__ = [
    "get_db_connection",
    "DatabaseConnection",
    "apply_migrations",
    "TranscriptRepository",
]
