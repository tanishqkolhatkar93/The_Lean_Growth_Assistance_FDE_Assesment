"""
Unit and integration tests for GroundedQAService, hallucination prevention, source formatting, and empty retrieval handling.
"""
import unittest
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.models.models import TranscriptDocument, QAResponse
from backend.retrieval.chunker import TranscriptChunker
from backend.retrieval.embedder import DeterministicEmbedder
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


if __name__ == "__main__":
    unittest.main()
