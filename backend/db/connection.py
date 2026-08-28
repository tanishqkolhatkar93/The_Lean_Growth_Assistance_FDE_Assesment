"""
Database connection manager and interface supporting PostgreSQL + pgvector and SQLite fallback.
"""
import os
import sqlite3
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple, Union

logger = logging.getLogger("backend.db.connection")


class DatabaseConnection:
    """
    Manages database connections. If a PostgreSQL driver (psycopg2 / psycopg) is present
    and DATABASE_URL is supplied, connects to PostgreSQL with pgvector.
    Otherwise, provides an SQLite-compatible interface for tests and local standalone runs.
    """

    def __init__(self, database_url: Optional[str] = None, fallback_to_sqlite: bool = True):
        self.database_url = database_url or os.getenv("DATABASE_URL", "")
        self.is_postgres = self.database_url.startswith("postgresql://") or self.database_url.startswith("postgres://")
        self.fallback_to_sqlite = fallback_to_sqlite or (os.getenv("DB_FALLBACK_TO_SQLITE", "true").lower() in ("true", "1"))
        self._pg_conn = None
        self._sqlite_conn = None

    def connect(self):
        if self.is_postgres:
            try:
                import psycopg2
                from psycopg2.extras import RealDictCursor
                self._pg_conn = psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
                self._pg_conn.autocommit = False
                logger.info("Connected to PostgreSQL database successfully.")
                return self._pg_conn
            except ImportError:
                logger.warning("psycopg2 is not installed; falling back to SQLite storage for local testing.")
                self.is_postgres = False
            except Exception as e:
                # Redact password from connection URL in logs
                sanitized_url = re.sub(r'(postgres(?:ql)?:\/\/[^:]+:)[^@]+(@)', r'\1[REDACTED_PASSWORD]\2', self.database_url)
                logger.error(f"Failed to connect to PostgreSQL at {sanitized_url}: {e}")
                if self.fallback_to_sqlite:
                    logger.warning("PostgreSQL unavailable. Falling back to local SQLite database.")
                    self.is_postgres = False
                else:
                    raise

        if not self.is_postgres:
            # Fallback to local SQLite file or in-memory
            db_path = os.getenv("SQLITE_DB_PATH", ":memory:")
            if db_path != ":memory:":
                os.makedirs(os.path.dirname(db_path), exist_ok=True)
            self._sqlite_conn = sqlite3.connect(db_path, check_same_thread=False)
            self._sqlite_conn.row_factory = sqlite3.Row
            self._sqlite_conn.execute("PRAGMA foreign_keys = ON;")
            logger.info(f"Connected to local SQLite storage ({db_path}).")
            return self._sqlite_conn

    def execute(self, query: str, params: Optional[Union[tuple, dict, list]] = None):
        """Execute a query and commit the transaction."""
        conn = self._get_active_conn()
        cursor = conn.cursor()
        try:
            if params is not None:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            conn.commit()
            return cursor
        except Exception as e:
            conn.rollback()
            logger.error(f"Database query execution error: {e}\nQuery: {query}")
            raise

    def executemany(self, query: str, params_list: List[Union[tuple, dict]]):
        """Execute multiple queries in batch and commit."""
        conn = self._get_active_conn()
        cursor = conn.cursor()
        try:
            cursor.executemany(query, params_list)
            conn.commit()
            return cursor
        except Exception as e:
            conn.rollback()
            logger.error(f"Database batch execution error: {e}")
            raise

    def fetchall(self, query: str, params: Optional[Union[tuple, dict, list]] = None) -> List[Dict[str, Any]]:
        """Execute a query and return all rows as dictionaries."""
        conn = self._get_active_conn()
        cursor = conn.cursor()
        if params is not None:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        rows = cursor.fetchall()
        if self.is_postgres:
            return [dict(r) for r in rows]
        else:
            return [dict(r) for r in rows]

    def fetchone(self, query: str, params: Optional[Union[tuple, dict, list]] = None) -> Optional[Dict[str, Any]]:
        """Execute a query and return one row as a dictionary."""
        conn = self._get_active_conn()
        cursor = conn.cursor()
        if params is not None:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        row = cursor.fetchone()
        if row is None:
            return None
        return dict(row)

    def close(self):
        if self._pg_conn:
            self._pg_conn.close()
            self._pg_conn = None
        if self._sqlite_conn:
            self._sqlite_conn.close()
            self._sqlite_conn = None

    def _get_active_conn(self):
        if self.is_postgres:
            if not self._pg_conn or self._pg_conn.closed:
                self.connect()
            return self._pg_conn
        else:
            if not self._sqlite_conn:
                self.connect()
            return self._sqlite_conn


_default_db: Optional[DatabaseConnection] = None


def get_db_connection(database_url: Optional[str] = None) -> DatabaseConnection:
    global _default_db
    if _default_db is None or database_url is not None:
        db = DatabaseConnection(database_url=database_url)
        db.connect()
        if database_url is None:
            _default_db = db
        return db
    return _default_db
