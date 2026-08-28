"""
Unit and integration tests for GroundedQAService, hallucination prevention, source formatting, and empty retrieval handling.
"""
import os
import unittest
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.models.models import TranscriptDocument, QAResponse
from backend.retrieval.chunker import TranscriptChunker
from backend.retrieval.embedder import BaseEmbedder, DeterministicEmbedder
from backend.retrieval.qa import GroundedQAService
from backend.retrieval.retriever import Retriever
from backend.llm.provider import DeterministicSynthesisProvider


class TestGroundedQA(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseConnection(":memory:")
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.embedder = DeterministicEmbedder()
        self.chunker = TranscriptChunker(chunk_size=120, chunk_overlap=20)

        # Seed sample episode
        self.doc = TranscriptDocument(
            document_id="doc_elena",
            episode_id="ep-103",
            episode_title="The PLG and Retention Playbook",
            guest="Elena Verna",
            source_url="https://www.lennysnewsletter.com/p/elena-verna",
            raw_content="Elena Verna: Product-led growth requires immediate time to value in self-serve onboarding. Monetization should follow habit loops.",
            cleaned_content="Elena Verna: Product-led growth requires immediate time to value in self-serve onboarding. Monetization should follow habit loops.",
            content_hash="hash_elena",
        )
        self.repository.upsert_document(self.doc)
        chunks = self.chunker.chunk_document(self.doc)
        for chk in chunks:
            chk.embedding = self.embedder.embed_text(chk.content)
        self.repository.insert_chunks(chunks)

        self.retriever = Retriever(
            repository=self.repository,
            embedder=self.embedder,
            top_k=3,
            relevance_threshold=0.01,
        )
        self.llm = DeterministicSynthesisProvider()
        self.qa_service = GroundedQAService(
            retriever=self.retriever,
            llm=self.llm,
            top_k=3,
            relevance_threshold=0.01,
        )

    def test_grounded_answer_generation(self):
        response: QAResponse = self.qa_service.answer_question(
            "What does Elena Verna say about product-led growth and onboarding?"
        )
        self.assertTrue(response.grounded)
        self.assertGreater(len(response.sources), 0)
        self.assertIn("Elena Verna", response.answer)
        
        # Verify JSON dictionary schema matches requirements
        data = response.to_dict()
        self.assertIn("answer", data)
        self.assertIn("sources", data)
        self.assertIn("grounded", data)
        self.assertEqual(data["grounded"], True)

        # Check source citation details
        source = data["sources"][0]
        self.assertEqual(source["document_id"], "doc_elena")
        self.assertEqual(source["guest"], "Elena Verna")
        self.assertEqual(source["episode_title"], "The PLG and Retention Playbook")
        self.assertEqual(source["source_url"], "https://www.lennysnewsletter.com/p/elena-verna")
        self.assertIsInstance(source["relevance"], float)

    def test_empty_retrieval_insufficient_evidence(self):
        # Query with impossibly high relevance threshold to test empty retrieval path
        response: QAResponse = self.qa_service.answer_question(
            "What is quantum gravity?",
            relevance_threshold=0.99,
        )
        self.assertFalse(response.grounded)
        self.assertEqual(len(response.sources), 0)
        self.assertIn("insufficient", response.answer.lower())

    def test_blank_question_handling(self):
        response = self.qa_service.answer_question("   ")
        self.assertFalse(response.grounded)
        self.assertEqual(response.sources, [])
        self.assertIn("provide a", response.answer.lower())


class TestOutOfScopeGuard(unittest.TestCase):
    """
    Regression tests for the out-of-scope relevance guard: queries that retrieve
    coincidental token matches (e.g. "What is the capital of the USA?" matching a
    chunk that merely mentions "USA") must be declined as insufficient evidence
    rather than answered with irrelevant grounding.
    """

    def setUp(self):
        os.environ.pop("RETRIEVAL_THRESHOLD", None)
        os.environ.pop("TOP_K", None)
        os.environ.pop("RETRIEVAL_RELEVANCE_GUARD", None)
        self.db = DatabaseConnection(":memory:")
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.embedder = DeterministicEmbedder()
        self.chunker = TranscriptChunker(chunk_size=120, chunk_overlap=20)

        # Seed an in-domain growth doc and a coincidental doc that shares a token
        # ("USA") with geography/trivia queries to simulate the reported defect.
        self._add_doc(
            "doc_elena", "ep-103", "Elena Verna", "The PLG and Retention Playbook",
            "Elena Verna: Product-led growth requires immediate time to value in self-serve "
            "onboarding. Monetization should follow habit loops.",
            "https://www.lennysnewsletter.com/p/elena-verna",
        )
        self._add_doc(
            "doc_us", "ep-200", "Ramesh Johari", "Marketplace lessons",
            "Ramesh Johari: Marketplace growth in the USA and Uber marketplace dynamics across "
            "US cities require scaled liquidity on both sides of the platform.",
            "https://www.lennysnewsletter.com/p/ramesh-johari",
        )

        self.retriever = Retriever(
            repository=self.repository,
            embedder=self.embedder,
            top_k=3,
        )
        self.llm = DeterministicSynthesisProvider()
        self.qa_service = GroundedQAService(
            retriever=self.retriever,
            llm=self.llm,
            top_k=3,
        )

    def _add_doc(self, doc_id, ep, guest, title, content, url):
        doc = TranscriptDocument(
            document_id=doc_id,
            episode_id=ep,
            episode_title=title,
            guest=guest,
            source_url=url,
            raw_content=content,
            cleaned_content=content,
            content_hash=f"hash_{doc_id}",
        )
        self.repository.upsert_document(doc)
        chunks = self.chunker.chunk_document(doc)
        for chk in chunks:
            chk.embedding = self.embedder.embed_text(chk.content)
        self.repository.insert_chunks(chunks)

    def test_out_of_scope_query_declined(self):
        """A clearly out-of-scope trivia query must be declined (grounded=False, no sources)."""
        response = self.qa_service.answer_question("What is the capital of the USA?")
        self.assertFalse(response.grounded)
        self.assertEqual(response.sources, [])
        self.assertIn("insufficient", response.answer.lower())

    def test_out_of_scope_not_grounded_on_coincidental_chunk(self):
        """The coincidentally-retrieved USA chunk must NOT be cited as evidence."""
        response = self.qa_service.answer_question("What is the capital of the USA?")
        for src in response.sources:
            self.assertNotIn("Ramesh Johari", src["guest"])
            self.assertNotIn("doc_us", src["document_id"])

    def test_in_domain_query_still_grounded(self):
        """A genuine in-domain question must remain grounded (no false negative)."""
        response = self.qa_service.answer_question("product-led growth and onboarding")
        self.assertTrue(response.grounded)
        self.assertGreater(len(response.sources), 0)
        self.assertIn("Elena Verna", response.answer)

    def test_follow_up_not_blocked_by_guard(self):
        """Multi-turn follow-ups must not be over-declined by the guard."""
        history = [{"role": "user", "content": "We were discussing US marketplace growth."}]
        response = self.qa_service.answer_question(
            "What is the capital of the USA?", history=history
        )
        # The guard runs on every turn, but it is evaluated against the history-aware
        # retrieval query (prior user turns + current question). Here the prepended
        # "US marketplace growth" supplies terms that DO match the retrieved US-
        # marketplace evidence, so this contextual follow-up stays grounded rather than
        # being declined. Pure pronoun/implicit references resolve via that context.
        answer = response.answer.lower()
        self.assertNotIn("do not provide evidence relevant to the question", answer)

    def test_out_of_scope_declined_even_with_history(self):
        """A clearly out-of-scope trivia question must be declined even when the session
        has prior turns (the app always sends history). Regression for the reported bug
        where 'Who won the 2022 World Cup?' was answered with coincidental citations."""
        history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi! How can I help with your product or growth questions today?"},
        ]
        response = self.qa_service.answer_question(
            "Who won the 2022 World Cup?", history=history
        )
        self.assertFalse(response.grounded)
        self.assertEqual(response.sources, [])
        self.assertIn("insufficient", response.answer.lower())


class _StubSemanticEmbedder(BaseEmbedder):
    """A non-DeterministicEmbedder stand-in (mirrors Gemini/Ollama semantic embedders)
    whose type is what matters for guard strictness selection. Behaves deterministically
    so retrieval still matches in tests."""

    dimension = 1536
    _inner = DeterministicEmbedder()

    def embed_text(self, text: str):
        return self._inner.embed_text(text)


class TestSemanticGuardDoesNotOverDecline(unittest.TestCase):
    """Production (semantic-embedder) mode must not over-decline legitimate in-domain
    questions just because the retrieved evidence's wording differs from the query."""

    def setUp(self):
        os.environ.pop("RETRIEVAL_RELEVANCE_GUARD", None)
        self.db = DatabaseConnection(":memory:")
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.chunker = TranscriptChunker(chunk_size=120, chunk_overlap=20)
        self._embedder = _StubSemanticEmbedder()
        self._add_doc(
            "doc_elena", "ep-103", "Elena Verna", "The PLG and Retention Playbook",
            "Elena Verna: Product-led growth requires immediate time to value in self-serve "
            "onboarding. Monetization should follow habit loops.",
            "https://www.lennysnewsletter.com/p/elena-verna",
        )

    def _add_doc(self, doc_id, ep, guest, title, content, url):
        doc = TranscriptDocument(
            document_id=doc_id, episode_id=ep, episode_title=title, guest=guest,
            source_url=url, raw_content=content, cleaned_content=content,
            content_hash=f"hash_{doc_id}",
        )
        self.repository.upsert_document(doc)
        chunks = self.chunker.chunk_document(doc)
        for chk in chunks:
            chk.embedding = self._embedder.embed_text(chk.content)
        self.repository.insert_chunks(chunks)

    def _make_service(self, embedder):
        retriever = Retriever(repository=self.repository, embedder=embedder, top_k=3)
        return GroundedQAService(retriever=retriever, llm=DeterministicSynthesisProvider(), top_k=3)

    def test_semantic_mode_in_domain_query_not_over_declined(self):
        """Regression: 'How can a company improve product-led growth retention?' must stay
        grounded with a semantic embedder. Before this fix the strict lexical guard wrongly
        declined it (matching only part of the query's terms against the evidence)."""
        self._embedder = _StubSemanticEmbedder()
        service = self._make_service(self._embedder)
        response = service.answer_question(
            "How can a company improve product-led growth retention?"
        )
        self.assertTrue(service._guard_strict is False, "semantic embedder => lenient guard")
        self.assertTrue(response.grounded)
        self.assertGreater(len(response.sources), 0)

    def test_semantic_mode_trivia_still_declined(self):
        """Even in lenient semantic mode, pure out-of-scope trivia with zero term overlap
        over the retrieved evidence must still be declined."""
        self._embedder = _StubSemanticEmbedder()
        service = self._make_service(self._embedder)
        response = service.answer_question("Who won the 2022 World Cup?")
        self.assertFalse(response.grounded)
        self.assertEqual(response.sources, [])
        self.assertIn("insufficient", response.answer.lower())

    def test_strict_mode_matches_deterministic_embedder(self):
        """The deterministic (demo/test) embedder must keep the strict majority rule so the
        original coincidental-citation defect stays fixed."""
        self._embedder = DeterministicEmbedder()
        service = self._make_service(self._embedder)
        self.assertTrue(service._guard_strict is True, "deterministic embedder => strict guard")
        response = service.answer_question("What is the capital of the USA?")
        self.assertFalse(response.grounded)


if __name__ == "__main__":
    unittest.main()
