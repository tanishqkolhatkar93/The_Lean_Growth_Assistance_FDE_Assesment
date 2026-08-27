"""
Tests for MetadataExtractor.
"""
import unittest
from backend.retrieval.metadata import MetadataExtractor


class TestMetadataExtractor(unittest.TestCase):
    def test_compute_hash(self):
        text1 = "Lenny: How do you think about viral loops?"
        text2 = "Lenny:   How do you think about    viral loops?  "
        # Should produce the same hash after whitespace normalization
        self.assertEqual(MetadataExtractor.compute_hash(text1), MetadataExtractor.compute_hash(text2))

    def test_deterministic_document_id(self):
        id1 = MetadataExtractor.generate_document_id("ep-120", "Brian Chesky")
        id2 = MetadataExtractor.generate_document_id("ep-120", "Brian Chesky")
        id3 = MetadataExtractor.generate_document_id("ep-121", "Brian Chesky")
        self.assertEqual(id1, id2)
        self.assertNotEqual(id1, id3)

    def test_source_url_validation_no_fabrication(self):
        # Valid URLs
        self.assertEqual(
            MetadataExtractor.validate_source_url("https://www.lennysnewsletter.com/p/brian-chesky"),
            "https://www.lennysnewsletter.com/p/brian-chesky"
        )
        self.assertEqual(
            MetadataExtractor.validate_source_url("http://youtube.com/watch?v=12345"),
            "http://youtube.com/watch?v=12345"
        )
        # Invalid / missing URLs should return empty string without fabricating
        self.assertEqual(MetadataExtractor.validate_source_url("not-a-valid-url"), "")
        self.assertEqual(MetadataExtractor.validate_source_url(""), "")
        self.assertEqual(MetadataExtractor.validate_source_url(None), "")

    def test_speaker_extraction(self):
        text = (
            "Lenny Rachitsky: Welcome.\n\n"
            "Brian Chesky: Thanks Lenny.\n\n"
            "Lenny Rachitsky: Let's dive into product strategy."
        )
        speakers = MetadataExtractor.extract_speakers(text)
        self.assertIn("Lenny Rachitsky", speakers)
        self.assertIn("Brian Chesky", speakers)


if __name__ == "__main__":
    unittest.main()
