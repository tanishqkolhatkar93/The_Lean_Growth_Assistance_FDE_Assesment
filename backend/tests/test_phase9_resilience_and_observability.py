"""
Phase 9 Production Readiness, Resilience, Failure-State, and Observability Test Suite.

Covers:
1. Observability:
   - Structured JSON logging exposes all required fields:
     `request_id`, `session_id`, `provider`, `model`, `retrieved_chunk_count`,
     `retrieval_latency_ms`, `llm_latency_ms`, `total_latency_ms`, `artifact_type`, `error_type`.
   - Strict Secret Hygiene: Verifies API keys, tokens, and database credentials are NEVER leaked into logs.
2. Resilience & Failure States:
   - Ollama unavailable (connection error -> handled with clean exception or graceful fallback).
   - Gemini key missing / placeholder (MissingAPIKeyError / safe fallback).
   - Gemini request timeout (ModelTimeoutError / clean timeout handling).
   - PostgreSQL unavailable / connection refused (safe fallback to SQLite / clear exception).
   - Empty retrieval (groundedness=False with explicit insufficient evidence messaging).
   - Invalid artifact creation (400 Bad Request for unsupported types or empty content).
   - Malformed API requests (missing fields, wrong HTTP methods, empty content -> 400 Bad Request).
"""
import io
import json
import logging
import os
import re
import socket
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

from backend.agent.orchestrator import AgentOrchestrator
from backend.agent.router import AgentRouter
from backend.api.router import APIRouter
from backend.api.schemas import CreateArtifactRequest, CreateSessionRequest, SendMessageRequest
from backend.api.service import ChatAPIService
from backend.db.connection import DatabaseConnection
from backend.db.repository import TranscriptRepository
from backend.llm.exceptions import (
    MissingAPIKeyError,
    ModelTimeoutError,
    ProviderUnavailableError,
)
from backend.llm.provider import (
    DeterministicSynthesisProvider,
    GeminiLLMProvider,
    OllamaLLMProvider,
    sanitize_for_logging,
)
from backend.observability.structured_logger import (
    StructuredEventLogger,
    sanitize_sensitive_data,
)
from backend.retrieval.qa import GroundedQAService
from backend.retrieval.retriever import Retriever


class TestPhase9Observability(unittest.TestCase):
    """
    Tests for structured JSON logging, required telemetry fields, and secret scrubbing.
    """

    def setUp(self):
        StructuredEventLogger.clear_history()

    def test_structured_log_exposes_all_required_fields(self):
        """Verifies all 10 mandatory KPI fields are exposed in the structured log."""
        event = StructuredEventLogger.log_event(
            request_id="req-test-12345",
            session_id="session-test-67890",
            provider="ollama",
            model="llama3.2",
            retrieved_chunk_count=4,
            retrieval_latency_ms=12.5,
            llm_latency_ms=180.4,
            total_latency_ms=210.0,
            artifact_type="markdown",
            error_type=None,
            status="success",
            route="ship30",
            grounded=True,
        )

        self.assertEqual(event["request_id"], "req-test-12345")
        self.assertEqual(event["session_id"], "session-test-67890")
        self.assertEqual(event["provider"], "ollama")
        self.assertEqual(event["model"], "llama3.2")
        self.assertEqual(event["retrieved_chunk_count"], 4)
        self.assertEqual(event["retrieval_latency_ms"], 12.5)
        self.assertEqual(event["llm_latency_ms"], 180.4)
        self.assertEqual(event["total_latency_ms"], 210.0)
        self.assertEqual(event["artifact_type"], "markdown")
        self.assertIsNone(event["error_type"])
        self.assertIn("timestamp", event)

    def test_secret_sanitizer_scrubs_gemini_keys_and_tokens(self):
        """Ensures API keys, auth bearer tokens, and DB passwords never leak into logs."""
        raw_text = "Call https://generativelanguage.googleapis.com/v1beta/models?key=AIzaSyA1234567890abcdefghijklmnopqrstuv"
        sanitized = sanitize_for_logging(raw_text)
        self.assertNotIn("AIzaSyA1234567890abcdefghijklmnopqrstuv", sanitized)
        self.assertIn("[REDACTED", sanitized)

        sensitive_dict = {
            "api_key": "AIzaSyD9876543210zyxwvutsrqponmlkjihgfedcb",
            "auth_header": "Bearer secret_jwt_token_12345.abcdef",
            "database_url": "postgresql://postgres:mySuperSecretDbPassword123@localhost:5432/lenny",
            "message": "User query asking for pricing",
        }
        sanitized_dict = sanitize_sensitive_data(sensitive_dict)
        self.assertEqual(sanitized_dict["api_key"], "[REDACTED]")
        self.assertEqual(sanitized_dict["auth_header"], "[REDACTED]")
        self.assertNotIn("mySuperSecretDbPassword123", str(sanitized_dict))
        self.assertEqual(sanitized_dict["message"], "User query asking for pricing")

    def test_structured_log_records_error_events(self):
        """Verifies error events are captured with categorized error_type."""
        event = StructuredEventLogger.log_event(
            request_id="req-err-001",
            session_id="session-err-001",
            provider="gemini",
            model="gemini-2.5-flash",
            retrieved_chunk_count=0,
            retrieval_latency_ms=0.0,
            llm_latency_ms=0.0,
            total_latency_ms=15.2,
            artifact_type="none",
            error_type="MissingAPIKeyError",
            status="error",
        )
        self.assertEqual(event["status"], "error")
        self.assertEqual(event["error_type"], "MissingAPIKeyError")


class TestPhase9Resilience(unittest.TestCase):
    """
    Tests for fault tolerance across missing credentials, service downtime, network timeouts,
    database unreachability, empty retrieval, and malformed inputs.
    """

    def setUp(self):
        self.db = DatabaseConnection(database_url=":memory:")
        self.db.connect()
        self.repo = TranscriptRepository(self.db)
        self.service = ChatAPIService(db=self.db)
        self.router = APIRouter(self.service)

    def tearDown(self):
        self.db.close()

    def test_ollama_unavailable_raises_or_falls_back(self):
        """Tests handling when local Ollama daemon is unreachable."""
        # When fallback is disabled: must raise a provider-availability failure.
        # Depending on the OS/network stack an unreachable port may surface as a
        # connection-refused (ProviderUnavailableError) or a connect timeout
        # (ModelTimeoutError), so we accept either availability-failure subclass.
        strict_provider = OllamaLLMProvider(
            base_url="http://127.0.0.1:59999",  # non-existent port
            fallback_to_offline=False,
        )
        with self.assertRaises((ProviderUnavailableError, ModelTimeoutError)):
            strict_provider.generate(prompt="Test prompt", timeout=1.0)

        # When fallback is enabled: gracefully returns deterministic synthesized output
        resilient_provider = OllamaLLMProvider(
            base_url="http://127.0.0.1:59999",
            fallback_to_offline=True,
        )
        res = resilient_provider.generate(prompt="Test prompt", timeout=1.0)
        self.assertTrue(len(res) > 0)

    def test_gemini_key_missing_raises_or_falls_back(self):
        """Tests handling when GEMINI_API_KEY is not configured or is a placeholder."""
        # Strict mode with empty key: raises MissingAPIKeyError
        strict_gemini = GeminiLLMProvider(
            api_key="",
            fallback_to_offline=False,
        )
        with self.assertRaises(MissingAPIKeyError):
            strict_gemini.generate(prompt="Explain PM career paths")

        placeholder_gemini = GeminiLLMProvider(
            api_key="your_gemini_api_key_here",
            fallback_to_offline=False,
        )
        with self.assertRaises(MissingAPIKeyError):
            placeholder_gemini.generate(prompt="Explain PM career paths")

        # Resilient mode: returns offline fallback
        resilient_gemini = GeminiLLMProvider(
            api_key="",
            fallback_to_offline=True,
        )
        fallback_res = resilient_gemini.generate(prompt="Explain PM career paths")
        self.assertTrue(len(fallback_res) > 0)

    @patch("urllib.request.urlopen")
    def test_gemini_timeout_handling(self, mock_urlopen):
        """Tests handling when Gemini API hangs or times out."""
        mock_urlopen.side_effect = socket.timeout("The read operation timed out")

        strict_gemini = GeminiLLMProvider(
            api_key="AIzaValidKeyForTesting12345678901234",
            fallback_to_offline=False,
        )
        with self.assertRaises(ModelTimeoutError):
            strict_gemini.generate(prompt="Test timeout query", timeout=0.1)

    def test_postgresql_unavailable_fallback(self):
        """Tests handling when PostgreSQL host is unreachable."""
        # DatabaseConnection with fallback_to_sqlite=True gracefully falls back
        db = DatabaseConnection(
            database_url="postgresql://user:secret@127.0.0.1:59998/nonexistent",
            fallback_to_sqlite=True,
        )
        conn = db.connect()
        self.assertIsNotNone(conn)
        self.assertFalse(db.is_postgres)

    def test_empty_retrieval_handling(self):
        """Tests that queries with no relevant transcripts return grounded=False and clean explanation."""
        qa = GroundedQAService(
            retriever=self.service.retriever,
            llm=DeterministicSynthesisProvider(),
        )
        res = qa.answer_question("What is the speed of light in deep vacuum astrophysics?")
        self.assertFalse(res.grounded)
        self.assertEqual(res.retrieval_count, 0)
        self.assertIn("insufficient evidence", res.answer.lower())

    def test_invalid_artifact_creation_returns_400(self):
        """Tests that invalid or malformed artifact payloads return 400 Bad Request."""
        # Missing required content
        code, body = self.router.dispatch(
            method="POST",
            path="/api/artifacts",
            body={"session_id": "sess-1", "message_id": "msg-1", "type": "html", "content": ""},
        )
        self.assertEqual(code, 400)
        self.assertIn("error", body)

        # Invalid artifact type
        code, body = self.router.dispatch(
            method="POST",
            path="/api/artifacts",
            body={"session_id": "sess-1", "message_id": "msg-1", "type": "executable_binary", "content": "test"},
        )
        self.assertEqual(code, 400)
        self.assertIn("error", body)

    def test_malformed_request_returns_400(self):
        """Tests that empty or malformed message payloads return 400 Bad Request."""
        session = self.service.create_session(CreateSessionRequest(title="Test Session"))

        # Empty content in message
        code, body = self.router.dispatch(
            method="POST",
            path=f"/api/sessions/{session.session_id}/messages",
            body={"content": "   "},
        )
        self.assertEqual(code, 400)
        self.assertIn("error", body)

        # Unrecognized HTTP method
        code, body = self.router.dispatch(
            method="PUT",
            path=f"/api/sessions/{session.session_id}/messages",
            body={"content": "test"},
        )
        self.assertEqual(code, 405)


if __name__ == "__main__":
    unittest.main()
