"""
Tests for Conversation and Session Persistence (Phase 6).
Verifies:
1. Session creation, retrieval, listing, deletion.
2. Message persistence for both user and assistant roles.
3. Strict session isolation (Session A never leaks to Session B).
4. Reloading sessions and verifying preserved conversation history and timestamps.
"""
import os
import unittest
import uuid
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.models.models import UserRecord, SessionRecord, MessageRecord


class TestSessionPersistence(unittest.TestCase):
    def setUp(self):
        # Use an isolated in-memory SQLite database for each test
        self.db = DatabaseConnection()
        self.db.is_postgres = False
        # Override connection to in-memory
        import sqlite3
        self.db._sqlite_conn = sqlite3.connect(":memory:")
        self.db._sqlite_conn.row_factory = sqlite3.Row
        apply_migrations(self.db)
        self.repo = TranscriptRepository(self.db)

    def tearDown(self):
        self.db.close()

    def test_create_and_get_session(self):
        session_id = f"sess-{uuid.uuid4().hex[:8]}"
        created = self.repo.create_session(session_id=session_id, title="Growth Retention Deep Dive")
        self.assertEqual(created.session_id, session_id)
        self.assertEqual(created.title, "Growth Retention Deep Dive")

        fetched = self.repo.get_session(session_id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.session_id, session_id)
        self.assertEqual(fetched.title, "Growth Retention Deep Dive")
        self.assertEqual(fetched.message_count, 0)

    def test_session_listing_and_order(self):
        s1 = self.repo.create_session(session_id="s1", title="First Chat")
        s2 = self.repo.create_session(session_id="s2", title="Second Chat")
        s3 = self.repo.create_session(session_id="s3", title="Third Chat")

        sessions = self.repo.get_sessions()
        self.assertEqual(len(sessions), 3)
        session_ids = [s.session_id for s in sessions]
        self.assertIn("s1", session_ids)
        self.assertIn("s2", session_ids)
        self.assertIn("s3", session_ids)

    def test_message_persistence_and_timestamps(self):
        session_id = "test-session-ts"
        self.repo.create_session(session_id=session_id, title="Timestamp Test")

        # Create user message
        u_msg = self.repo.create_message(
            message_id="msg-u-1",
            session_id=session_id,
            role="user",
            content="What are growth loops?",
            created_at="2026-08-27 10:00:00",
        )
        self.assertEqual(u_msg.role, "user")
        self.assertEqual(u_msg.content, "What are growth loops?")
        self.assertEqual(u_msg.created_at, "2026-08-27 10:00:00")

        # Create assistant message with sources
        sources = [
            {"document_id": "doc1", "episode_title": "Elena Verna", "guest": "Elena Verna", "relevance": 0.92}
        ]
        a_msg = self.repo.create_message(
            message_id="msg-a-1",
            session_id=session_id,
            role="assistant",
            content="Growth loops are self-reinforcing systems.",
            sources=sources,
            route="qa",
            model="ollama:llama3.2",
            grounded=True,
            latency_ms=450,
            created_at="2026-08-27 10:00:02",
        )
        self.assertEqual(a_msg.role, "assistant")
        self.assertEqual(len(a_msg.sources), 1)
        self.assertEqual(a_msg.latency_ms, 450)

        # Retrieve messages
        messages = self.repo.get_messages_by_session_id(session_id)
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].message_id, "msg-u-1")
        self.assertEqual(messages[0].role, "user")
        self.assertEqual(messages[1].message_id, "msg-a-1")
        self.assertEqual(messages[1].role, "assistant")
        self.assertEqual(messages[1].sources[0]["guest"], "Elena Verna")

    def test_strict_session_isolation(self):
        """
        Session A must NEVER receive or leak messages from Session B.
        """
        sess_a = "session-A"
        sess_b = "session-B"
        self.repo.create_session(session_id=sess_a, title="Session Alpha")
        self.repo.create_session(session_id=sess_b, title="Session Beta")

        # Populate Session A
        self.repo.create_message(
            message_id="msg-a1",
            session_id=sess_a,
            role="user",
            content="Confidential question in Session A",
        )
        self.repo.create_message(
            message_id="msg-a2",
            session_id=sess_a,
            role="assistant",
            content="Confidential answer for Session A",
        )

        # Populate Session B
        self.repo.create_message(
            message_id="msg-b1",
            session_id=sess_b,
            role="user",
            content="Public question in Session B",
        )

        # Verify Session A messages
        msgs_a = self.repo.get_messages_by_session_id(sess_a)
        self.assertEqual(len(msgs_a), 2)
        for m in msgs_a:
            self.assertEqual(m.session_id, sess_a)
            self.assertNotIn("Session B", m.content)

        # Verify Session B messages
        msgs_b = self.repo.get_messages_by_session_id(sess_b)
        self.assertEqual(len(msgs_b), 1)
        self.assertEqual(msgs_b[0].session_id, sess_b)
        self.assertNotIn("Confidential", msgs_b[0].content)

    def test_delete_session_cascades_messages(self):
        session_id = "to-delete"
        self.repo.create_session(session_id=session_id, title="Doomed Chat")
        self.repo.create_message(
            message_id="msg-del-1",
            session_id=session_id,
            role="user",
            content="Hello goodbye",
        )

        # Delete session
        self.repo.delete_session(session_id)
        self.assertIsNone(self.repo.get_session(session_id))
        self.assertEqual(len(self.repo.get_messages_by_session_id(session_id)), 0)


if __name__ == "__main__":
    unittest.main()
