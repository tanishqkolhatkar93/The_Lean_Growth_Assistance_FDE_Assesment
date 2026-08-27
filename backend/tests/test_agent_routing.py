"""
Unit and integration tests for LLM Provider abstraction and Agent Routing.
Tests Ollama routing, Gemini routing, missing keys, timeouts, unavailable providers, and invalid providers.
"""
import os
import unittest
from unittest.mock import MagicMock, patch

from backend.agent.orchestrator import AgentOrchestrator
from backend.agent.router import AgentRouter
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.llm.exceptions import (
    InvalidProviderError,
    MissingAPIKeyError,
    ModelTimeoutError,
    ProviderUnavailableError,
)
from backend.llm.provider import (
    DeterministicSynthesisProvider,
    GeminiLLMProvider,
    OllamaLLMProvider,
    get_llm_provider,
    sanitize_for_logging,
)
from backend.models.agent_models import RouteType
from backend.models.models import TranscriptDocument
from backend.retrieval.chunker import TranscriptChunker
from backend.retrieval.embedder import DeterministicEmbedder
from backend.retrieval.retriever import Retriever


class TestLLMProviders(unittest.TestCase):
    """Tests for Provider Abstraction, Ollama, Gemini, Error Handling, and Secret Hygiene."""

    def test_default_provider_is_ollama(self):
        with patch.dict(os.environ, {}, clear=True):
            provider = get_llm_provider()
            self.assertIsInstance(provider, OllamaLLMProvider)
            self.assertTrue(provider.provider_name.startswith("ollama:"))

    def test_config_driven_provider_selection(self):
        gemini_p = get_llm_provider("gemini", api_key="test-key-123")
        self.assertIsInstance(gemini_p, GeminiLLMProvider)

        ollama_p = get_llm_provider("ollama")
        self.assertIsInstance(ollama_p, OllamaLLMProvider)

        det_p = get_llm_provider("deterministic")
        self.assertIsInstance(det_p, DeterministicSynthesisProvider)

    def test_invalid_provider_raises_error(self):
        with self.assertRaises(InvalidProviderError):
            get_llm_provider("anthropic_claude")

    def test_missing_gemini_key_raises_error(self):
        with patch.dict(os.environ, {}, clear=True):
            provider = GeminiLLMProvider(api_key=None, fallback_to_offline=False)
            with self.assertRaises(MissingAPIKeyError):
                provider.generate(prompt="What is product-market fit?")

    def test_placeholder_gemini_key_raises_error(self):
        provider = GeminiLLMProvider(api_key="MY_GEMINI_API_KEY", fallback_to_offline=False)
        with self.assertRaises(MissingAPIKeyError):
            provider.generate(prompt="What is growth?")

    def test_ollama_unavailable_raises_error(self):
        # Point to invalid local port without fallback
        provider = OllamaLLMProvider(
            base_url="http://localhost:59999",
            model="llama3.2",
            fallback_to_offline=False,
        )
        with self.assertRaises(ProviderUnavailableError):
            provider.generate(prompt="Test prompt")

    @patch("urllib.request.urlopen")
    def test_timeout_handling(self, mock_urlopen):
        import socket
        mock_urlopen.side_effect = socket.timeout("Read timed out")

        # Test Ollama Timeout
        ollama_p = OllamaLLMProvider(fallback_to_offline=False)
        with self.assertRaises(ModelTimeoutError):
            ollama_p.generate(prompt="Test prompt", timeout=0.01)

        # Test Gemini Timeout
        gemini_p = GeminiLLMProvider(api_key="valid-key", fallback_to_offline=False)
        with self.assertRaises(ModelTimeoutError):
            gemini_p.generate(prompt="Test prompt", timeout=0.01)

    def test_secret_sanitization_for_logging(self):
        secret_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaSyD_SECRET_KEY_12345"
        sanitized = sanitize_for_logging(secret_url)
        self.assertNotIn("AIzaSyD_SECRET_KEY_12345", sanitized)
        self.assertIn("[REDACTED", sanitized)

        bearer_header = "Authorization: Bearer secret_token_xyz"
        sanitized_header = sanitize_for_logging(bearer_header)
        self.assertNotIn("secret_token_xyz", sanitized_header)
        self.assertIn("[REDACTED_TOKEN]", sanitized_header)


class TestAgentRouter(unittest.TestCase):
    """Tests for Intent Classification and Route Selection (QA, Ship30, Artifact)."""

    def setUp(self):
        self.router = AgentRouter()

    def test_route_to_qa(self):
        decision = self.router.classify("What is the difference between growth loops and funnels according to Casey Winters?")
        self.assertEqual(decision.route, RouteType.QA)
        self.assertGreaterEqual(decision.confidence, 0.8)

    def test_route_to_ship30(self):
        queries = [
            "Write a Ship 30 atomic essay about Brian Chesky's founder mode.",
            "Can you write an essay on product-led growth onboarding?",
            "Turn Casey Winters' insights into a 250-word essay",
            "Generate a ship30 post on PMF score",
        ]
        for q in queries:
            decision = self.router.classify(q)
            self.assertEqual(decision.route, RouteType.SHIP30, f"Failed for query: {q}")

    def test_route_to_artifact(self):
        queries = [
            "Generate an HTML component card comparing growth loops vs funnels.",
            "Create an interactive HTML table of the PMF frameworks.",
            "Render an HTML snippet summarizing Elena Verna's PLG playbook.",
            "Format as HTML cards for executive presentation",
        ]
        for q in queries:
            decision = self.router.classify(q)
            self.assertEqual(decision.route, RouteType.ARTIFACT, f"Failed for query: {q}")
            self.assertEqual(decision.target_format, "html")


class TestAgentOrchestration(unittest.TestCase):
    """Integration test verifying end-to-end execution of QA, Ship30, and Artifact routes."""

    def setUp(self):
        self.db = DatabaseConnection(":memory:")
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.embedder = DeterministicEmbedder()
        self.chunker = TranscriptChunker(chunk_size=100, chunk_overlap=20)

        # Seed sample transcript
        doc = TranscriptDocument(
            document_id="doc_casey",
            episode_id="ep-casey",
            episode_title="Growth Loops and Funnels",
            guest="Casey Winters",
            source_url="https://www.lennysnewsletter.com/p/casey-winters",
            raw_content="Casey Winters: A growth loop is a closed system where outputs reinvest into acquisition.",
            cleaned_content="Casey Winters: A growth loop is a closed system where outputs reinvest into acquisition. Retention is key.",
            content_hash="hash_casey",
        )
        self.repository.upsert_document(doc)
        chunks = self.chunker.chunk_document(doc)
        for chk in chunks:
            chk.embedding = self.embedder.embed_text(chk.content)
        self.repository.insert_chunks(chunks)

        self.retriever = Retriever(repository=self.repository, embedder=self.embedder, top_k=3, relevance_threshold=0.01)
        self.llm = DeterministicSynthesisProvider()
        self.orchestrator = AgentOrchestrator(
            retriever=self.retriever,
            llm_provider=self.llm,
        )

    def test_orchestrator_qa_flow(self):
        res = self.orchestrator.process("What are growth loops?")
        self.assertEqual(res.route, RouteType.QA)
        self.assertTrue(res.grounded)
        self.assertGreater(len(res.sources), 0)
        self.assertIn("Casey Winters", res.content)

    def test_orchestrator_ship30_flow(self):
        res = self.orchestrator.process("Write a Ship 30 atomic essay about growth loops")
        self.assertEqual(res.route, RouteType.SHIP30)
        self.assertIn(res.artifact_type, ("markdown", "ship30_atomic_essay"))
        self.assertTrue(res.grounded)
        self.assertIn("Growth Blueprint", res.content)
        self.assertTrue("Takeaway" in res.content)


    def test_orchestrator_artifact_flow(self):
        res = self.orchestrator.process("Generate an HTML card for growth loops")
        self.assertEqual(res.route, RouteType.ARTIFACT)
        self.assertIn(res.artifact_type, ("html", "html_component"))
        self.assertTrue(res.grounded)
        self.assertIn("lenny-artifact", res.content)



if __name__ == "__main__":
    unittest.main()
