"""
End-to-End Chat & API Endpoint Tests (Phase 6).
Tests the complete cycle:
Create session -> Send question -> Retrieve answer -> Reload session -> Conversation still exists.
"""
import sqlite3
import unittest
import uuid
from backend.api.router import APIRouter
from backend.api.service import ChatAPIService
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations


class TestChatAPI(unittest.TestCase):
    def setUp(self):
        # Create isolated in-memory DB
        self.db = DatabaseConnection()
        self.db.is_postgres = False
        self.db._sqlite_conn = sqlite3.connect(":memory:")
        self.db._sqlite_conn.row_factory = sqlite3.Row
        apply_migrations(self.db)

        # Seed sample transcript data into database for grounded retrieval
        self._seed_sample_transcripts()

        # Initialize service and router
        self.service = ChatAPIService(db=self.db)
        self.router = APIRouter(service=self.service)

    def _seed_sample_transcripts(self):
        import json
        # Insert a document
        self.db.execute(
            """
            INSERT INTO transcript_documents (
                document_id, episode_id, episode_title, guest, source_url, raw_content, cleaned_content, content_hash, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "doc-elena",
                "ep-elena",
                "Elena Verna on B2B Growth Loops and PLG",
                "Elena Verna",
                "https://lennygrowth.com/episodes/elena-verna",
                "Retention is the ultimate foundation of any scalable growth engine.",
                "Retention is the ultimate foundation of any scalable growth engine. If your product does not retain users, paid acquisition is just pouring water into a leaky bucket.",
                "hash-elena",
                json.dumps({"episode_num": 105}),
            ),
        )
        # Insert a chunk
        self.db.execute(
            """
            INSERT INTO transcript_chunks (
                chunk_id, document_id, episode_id, episode_title, guest, source_url, chunk_index, content, token_count, embedding, metadata, content_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "chunk-elena-1",
                "doc-elena",
                "ep-elena",
                "Elena Verna on B2B Growth Loops and PLG",
                "Elena Verna",
                "https://lennygrowth.com/episodes/elena-verna",
                0,
                "Retention is the ultimate foundation of any scalable growth engine. If your product does not retain users, paid acquisition is just pouring water into a leaky bucket.",
                32,
                json.dumps([0.1] * 1536),
                json.dumps({}),
                "hash-chunk-1",
            ),
        )

    def tearDown(self):
        self.db.close()

    def test_health_endpoint(self):
        status, res = self.router.dispatch("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(res["status"], "healthy")

    def test_readiness_endpoint(self):
        status, res = self.router.dispatch("GET", "/api/health/ready")
        self.assertEqual(status, 200)
        self.assertEqual(res["status"], "ready")
        self.assertIn("checks", res)
        self.assertIn("database", res["checks"])
        self.assertIn("vector", res["checks"])
        self.assertIn("models", res["checks"])

    def test_model_options_endpoint(self):
        status, res = self.router.dispatch("GET", "/api/models")
        self.assertEqual(status, 200)
        self.assertIn("models", res)
        self.assertTrue(len(res["models"]) >= 2)
        provider_names = [m["provider"] for m in res["models"]]
        self.assertIn("ollama", provider_names)
        self.assertIn("gemini", provider_names)

    def test_end_to_end_chat_persistence_flow(self):
        """
        Step 1: Create session
        Step 2: Send question
        Step 3: Retrieve answer
        Step 4: Reload session
        Step 5: Verify conversation still exists & has correct isolation
        """
        # Step 1: Create session
        status, sess_res = self.router.dispatch(
            "POST",
            "/api/sessions",
            body={"title": "Elena Verna Retention Study"},
        )
        self.assertEqual(status, 201)
        session_id = sess_res["session_id"]
        self.assertIsNotNone(session_id)
        self.assertEqual(sess_res["title"], "Elena Verna Retention Study")

        # Step 2: Send question
        status, msg_res = self.router.dispatch(
            "POST",
            f"/api/sessions/{session_id}/messages",
            body={
                "content": "Why is retention critical before scaling paid marketing according to Elena Verna?",
                "provider": "ollama",
                "skill_hint": "qa",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(msg_res["role"], "assistant")
        self.assertIsNotNone(msg_res["content"])
        self.assertTrue(len(msg_res["content"]) > 0)
        self.assertEqual(msg_res["route"], "qa")

        # Step 3: Retrieve answer messages
        status, msgs_res = self.router.dispatch(
            "GET",
            f"/api/sessions/{session_id}/messages",
        )
        self.assertEqual(status, 200)
        messages = msgs_res["messages"]
        self.assertEqual(len(messages), 2)  # 1 user + 1 assistant
        self.assertEqual(messages[0]["role"], "user")
        self.assertEqual(messages[0]["content"], "Why is retention critical before scaling paid marketing according to Elena Verna?")
        self.assertEqual(messages[1]["role"], "assistant")

        # Step 4: Reload session from sessions list
        status, list_res = self.router.dispatch("GET", "/api/sessions")
        self.assertEqual(status, 200)
        matching = [s for s in list_res["sessions"] if s["session_id"] == session_id]
        self.assertEqual(len(matching), 1)
        reloaded_session = matching[0]

        # Step 5: Conversation still exists
        self.assertEqual(reloaded_session["session_id"], session_id)
        self.assertEqual(reloaded_session["message_count"], 2)

        # Retrieve individual session
        status, single_res = self.router.dispatch("GET", f"/api/sessions/{session_id}")
        self.assertEqual(status, 200)
        self.assertEqual(single_res["session_id"], session_id)

    def test_validation_errors(self):
        # Empty message content
        status, res = self.router.dispatch(
            "POST",
            "/api/sessions/test-sess/messages",
            body={"content": "   "},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", res)

        # 404 for non-existent endpoint
        status, res = self.router.dispatch("GET", "/api/unknown/path")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
