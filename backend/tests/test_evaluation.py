"""
Tests for the evaluation dataset and retrieval evaluation metrics computation.
"""
import unittest
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.eval.dataset import EVALUATION_DATASET
from backend.eval.evaluate_retrieval import evaluate_retrieval, seed_evaluation_sample_corpus
from backend.retrieval.embedder import DeterministicEmbedder
from backend.retrieval.retriever import Retriever


class TestEvaluationDataset(unittest.TestCase):
    def test_evaluation_dataset_structure(self):
        self.assertGreaterEqual(len(EVALUATION_DATASET), 10)
        for item in EVALUATION_DATASET:
            self.assertIn("id", item)
            self.assertIn("question", item)
            self.assertIn("topic", item)
            self.assertIn("keywords", item)
            self.assertTrue(len(item["keywords"]) > 0)
            self.assertTrue(len(item["question"]) > 10)

    def test_evaluate_retrieval_metrics(self):
        db = DatabaseConnection(":memory:")
        apply_migrations(db)
        repository = TranscriptRepository(db)
        embedder = DeterministicEmbedder()

        seed_evaluation_sample_corpus(repository, embedder)

        retriever = Retriever(repository=repository, embedder=embedder, top_k=5, relevance_threshold=0.0)
        
        # Test on a small slice of questions
        test_subset = EVALUATION_DATASET[:5]
        metrics = evaluate_retrieval(retriever, test_subset, k_list=[1, 3, 5])

        self.assertEqual(metrics["total_queries"], 5)
        self.assertIn("hit_rate_at_1", metrics)
        self.assertIn("hit_rate_at_3", metrics)
        self.assertIn("hit_rate_at_5", metrics)
        self.assertIn("mean_reciprocal_rank", metrics)
        self.assertIn("mean_precision", metrics)
        self.assertGreaterEqual(metrics["hit_rate_at_3"], 0.5)


if __name__ == "__main__":
    unittest.main()
