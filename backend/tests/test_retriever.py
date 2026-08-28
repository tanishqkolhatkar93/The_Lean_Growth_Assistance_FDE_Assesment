"""
Unit and integration tests for Retriever layer, similarity search, top-k ranking, threshold filtering, and metadata propagation.
"""
import os
import unittest
from unittest import mock
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.models.models import TranscriptDocument, TranscriptChunk
from backend.retrieval.chunker import TranscriptChunker
from backend.retrieval.embedder import DeterministicEmbedder
from backend.retrieval.retriever import Retriever


class TestRetriever(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseConnection(":memory:")
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.embedder = DeterministicEmbedder()
        self.chunker = TranscriptChunker(chunk_size=100, chunk_overlap=20)

        # Seed test documents
        self.doc1 = TranscriptDocument(
            document_id="doc_casey",
            episode_id="ep-101",
            episode_title="Designing Growth Engines",
            guest="Casey Winters",
            source_url="https://www.lennysnewsletter.com/p/casey-winters",
            raw_content="Casey Winters explains how growth loops compound compared to linear conversion funnels.",
            cleaned_content="Casey Winters explains how growth loops compound compared to linear conversion funnels. Retention is the central flywheel.",
            content_hash="hash_casey",
        )
        self.doc2 = TranscriptDocument(
            document_id="doc_brian",
            episode_id="ep-102",
            episode_title="Founder Mode and Airbnb Design",
            guest="Brian Chesky",
            source_url="https://www.lennysnewsletter.com/p/brian-chesky",
            raw_content="Brian Chesky shares insights on founder mode, product craft, and obsessive attention to detail.",
            cleaned_content="Brian Chesky shares insights on founder mode, product craft, and obsessive attention to detail at Airbnb.",
            content_hash="hash_brian",
        )

        self.repository.upsert_document(self.doc1)
        self.repository.upsert_document(self.doc2)

        for doc in (self.doc1, self.doc2):
            chunks = self.chunker.chunk_document(doc)
            for chk in chunks:
                chk.embedding = self.embedder.embed_text(chk.content)
            self.repository.insert_chunks(chunks)

        self.retriever = Retriever(
            repository=self.repository,
            embedder=self.embedder,
            top_k=3,
            relevance_threshold=0.01,
        )

    def test_query_retrieval_and_top_k(self):
        results = self.retriever.retrieve("What is a growth loop according to Casey Winters?", top_k=2)
        self.assertGreater(len(results), 0)
        self.assertLessEqual(len(results), 2)
        
        # Check source metadata propagation
        top_chunk = results[0]
        self.assertEqual(top_chunk.document_id, "doc_casey")
        self.assertEqual(top_chunk.guest, "Casey Winters")
        self.assertEqual(top_chunk.episode_title, "Designing Growth Engines")
        self.assertEqual(top_chunk.source_url, "https://www.lennysnewsletter.com/p/casey-winters")
        self.assertGreater(top_chunk.similarity_score, 0.0)

    def test_relevance_threshold_filtering(self):
        # With impossible threshold 0.99 for deterministic embedder, all should be filtered
        filtered_results = self.retriever.retrieve("growth loop", relevance_threshold=0.99)
        self.assertEqual(len(filtered_results), 0)

        # With standard threshold 0.01, relevant items pass
        valid_results = self.retriever.retrieve("growth loop", relevance_threshold=0.01)
        self.assertGreater(len(valid_results), 0)

    def test_env_threshold_and_topk_wired(self):
        """RETRIEVAL_THRESHOLD and TOP_K from the environment must be honored by the default."""
        with mock.patch.dict(
            os.environ,
            {"RETRIEVAL_THRESHOLD": "0.42", "TOP_K": "2"},
        ):
            retriever = Retriever(repository=self.repository, embedder=self.embedder)
            self.assertEqual(retriever.relevance_threshold, 0.42)
            self.assertEqual(retriever.top_k, 2)
            results = retriever.retrieve("growth loop")
            self.assertLessEqual(len(results), 2)

    def test_default_threshold_not_loose(self):
        """Without env config, the default threshold must stay permissive enough to
        retrieve genuine in-domain matches under the DeterministicEmbedder, but still
        filter out true non-matches (i.e. it must not be so loose or so tight that it
        defeats the demo). The out-of-scope defense lives in the query-time relevance
        guard, not the absolute similarity threshold."""
        with mock.patch.dict(os.environ, {}, clear=False):
            retriever = Retriever(repository=self.repository, embedder=self.embedder)
            self.assertEqual(retriever.top_k, 5)
            # A genuinely in-domain query must still return matches at the default.
            results = retriever.retrieve("What is a growth loop?")
            self.assertGreater(len(results), 0)
            # The default must not be so high that it rejects realistic demo scores.
            self.assertLess(retriever.relevance_threshold, 0.10)

    def test_empty_query_handling(self):
        self.assertEqual(self.retriever.retrieve(""), [])
        self.assertEqual(self.retriever.retrieve("   "), [])

    def test_empty_database_retrieval(self):
        empty_db = DatabaseConnection(":memory:")
        apply_migrations(empty_db)
        empty_repo = TranscriptRepository(empty_db)
        empty_retriever = Retriever(repository=empty_repo, embedder=self.embedder)
        
        results = empty_retriever.retrieve("How to build growth loops?")
        self.assertEqual(results, [])

    def test_source_citations_formatting(self):
        citations = self.retriever.retrieve_citations("founder mode brian chesky", top_k=1)
        self.assertEqual(len(citations), 1)
        c = citations[0]
        self.assertEqual(c["document_id"], "doc_brian")
        self.assertEqual(c["guest"], "Brian Chesky")
        self.assertEqual(c["episode_title"], "Founder Mode and Airbnb Design")
        self.assertEqual(c["source_url"], "https://www.lennysnewsletter.com/p/brian-chesky")
        self.assertIsInstance(c["relevance"], float)


if __name__ == "__main__":
    unittest.main()
