"""
Tests for TranscriptChunker.
"""
import unittest
from backend.models.models import TranscriptDocument
from backend.retrieval.chunker import TranscriptChunker


class TestTranscriptChunker(unittest.TestCase):
    def setUp(self):
        self.doc = TranscriptDocument(
            document_id="doc_test_123",
            episode_id="ep-101",
            episode_title="Designing Growth Engines",
            guest="Casey Winters",
            source_url="https://www.lennysnewsletter.com/p/casey-winters",
            raw_content="Raw text...",
            cleaned_content="",
            metadata={"topics": ["Growth", "Loops"]}
        )

    def test_chunk_splitting_and_preservation(self):
        # Generate 20 paragraphs of ~30 words each
        paragraphs = []
        for i in range(20):
            paragraphs.append(f"Lenny: Paragraph {i} is discussing customer acquisition loops and user retention mechanics for high growth startups.")
        self.doc.cleaned_content = "\n\n".join(paragraphs)

        chunker = TranscriptChunker(chunk_size=60, chunk_overlap=15)
        chunks = chunker.chunk_document(self.doc)

        self.assertGreater(len(chunks), 1)

        # Check preserved metadata on every chunk
        for i, chunk in enumerate(chunks):
            self.assertEqual(chunk.document_id, "doc_test_123")
            self.assertEqual(chunk.episode_id, "ep-101")
            self.assertEqual(chunk.episode_title, "Designing Growth Engines")
            self.assertEqual(chunk.guest, "Casey Winters")
            self.assertEqual(chunk.source_url, "https://www.lennysnewsletter.com/p/casey-winters")
            self.assertEqual(chunk.chunk_index, i)
            self.assertTrue(chunk.chunk_id.startswith("doc_test_123_chk_"))
            self.assertTrue(len(chunk.content) > 0)
            self.assertEqual(chunk.metadata["topics"], ["Growth", "Loops"])

    def test_invalid_parameters_raise_error(self):
        with self.assertRaises(ValueError):
            TranscriptChunker(chunk_size=0)

        with self.assertRaises(ValueError):
            TranscriptChunker(chunk_size=100, chunk_overlap=100)

        with self.assertRaises(ValueError):
            TranscriptChunker(chunk_size=100, chunk_overlap=-10)

    def test_empty_document(self):
        self.doc.cleaned_content = ""
        self.doc.raw_content = ""
        chunker = TranscriptChunker(chunk_size=500, chunk_overlap=50)
        chunks = chunker.chunk_document(self.doc)
        self.assertEqual(len(chunks), 0)


if __name__ == "__main__":
    unittest.main()
