"""
Tests for Ingestion Pipeline Idempotency, Duplicate Prevention, and Retrieval.
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.retrieval.embedder import DeterministicEmbedder
from backend.retrieval.pipeline import IngestionPipeline


class TestIngestionPipelineIdempotency(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db = DatabaseConnection(database_url="")  # in-memory sqlite
        apply_migrations(self.db)
        self.repo = TranscriptRepository(db=self.db)
        self.embedder = DeterministicEmbedder()

        # Seed sample transcript
        sample_file = Path(self.temp_dir) / "elena-verna.md"
        content = """---
episode_id: "ep-045"
episode_title: "Elena Verna on B2B Product-Led Growth"
guest: "Elena Verna"
source_url: "https://www.lennysnewsletter.com/p/elena-verna"
---

# Elena Verna on B2B Product-Led Growth

Lenny: Elena, what is the core foundation of product-led growth in B2B?

Elena Verna: PLG is about using the product as the primary vehicle to acquire, activate, and retain customers. You have to remove friction before the paywall.

Lenny: How do you balance PLG with enterprise sales motions?

Elena Verna: Product-led sales bridges the two. The product generates high intent usage data, which signals sales when an account is ready to expand.
"""
        with open(sample_file, "w", encoding="utf-8") as f:
            f.write(content)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)
        self.db.close()

    def test_idempotent_ingestion_avoids_duplicates(self):
        pipeline = IngestionPipeline(
            data_dir=self.temp_dir,
            chunk_size=50,
            chunk_overlap=10,
            embedder=self.embedder,
            repository=self.repo,
            force_reingest=False
        )

        # Run 1: First ingestion
        res1 = pipeline.run()
        self.assertEqual(res1.documents_processed, 1)
        self.assertEqual(res1.documents_skipped, 0)
        self.assertGreater(res1.chunks_indexed, 0)
        first_chunk_count = self.repo.count_chunks()
        self.assertEqual(first_chunk_count, res1.chunks_indexed)

        # Run 2: Repeat ingestion without changes
        res2 = pipeline.run()
        self.assertEqual(res2.documents_processed, 0)
        self.assertEqual(res2.documents_skipped, 1)  # Skipped because content hash is identical
        self.assertEqual(res2.chunks_indexed, 0)

        # Ensure database count has not duplicated
        self.assertEqual(self.repo.count_chunks(), first_chunk_count)
        self.assertEqual(self.repo.count_documents(), 1)

    def test_force_reingestion_updates_cleanly(self):
        pipeline = IngestionPipeline(
            data_dir=self.temp_dir,
            chunk_size=50,
            chunk_overlap=10,
            embedder=self.embedder,
            repository=self.repo,
            force_reingest=True
        )

        # Run 1
        res1 = pipeline.run()
        first_chunk_count = self.repo.count_chunks()

        # Run 2 with force=True
        res2 = pipeline.run()
        self.assertEqual(res2.documents_processed, 1)
        self.assertEqual(res2.documents_skipped, 0)

        # Ensure no chunk count duplication occurred
        self.assertEqual(self.repo.count_chunks(), first_chunk_count)

    def test_vector_similarity_search(self):
        pipeline = IngestionPipeline(
            data_dir=self.temp_dir,
            chunk_size=50,
            chunk_overlap=10,
            embedder=self.embedder,
            repository=self.repo
        )
        pipeline.run()

        # Search for PLG concepts
        query_vec = self.embedder.embed_text("product led growth enterprise sales")
        results = self.repo.search_similar(query_vec, top_k=2)

        self.assertGreater(len(results), 0)
        top = results[0]
        self.assertEqual(top.guest, "Elena Verna")
        self.assertEqual(top.episode_id, "ep-045")
        self.assertEqual(top.source_url, "https://www.lennysnewsletter.com/p/elena-verna")
        self.assertGreater(top.similarity_score, 0.0)


if __name__ == "__main__":
    unittest.main()
