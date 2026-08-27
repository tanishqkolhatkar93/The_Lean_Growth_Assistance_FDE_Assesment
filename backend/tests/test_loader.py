"""
Tests for TranscriptLoader.
"""
import os
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from backend.retrieval.loader import TranscriptLoader


class TestTranscriptLoader(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.loader = TranscriptLoader(data_dir=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_load_markdown_with_frontmatter(self):
        file_path = Path(self.temp_dir) / "brian-chesky.md"
        content = """---
episode_id: "ep-120"
episode_title: "Brian Chesky on Airbnb Culture"
guest: "Brian Chesky"
source_url: "https://www.lennysnewsletter.com/p/brian-chesky"
---

# Brian Chesky on Airbnb Culture

Lenny: Welcome Brian.
Brian: Thanks Lenny.
"""
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        docs = list(self.loader.load_all())
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["episode_id"], "ep-120")
        self.assertEqual(docs[0]["guest"], "Brian Chesky")
        self.assertEqual(docs[0]["source_url"], "https://www.lennysnewsletter.com/p/brian-chesky")
        self.assertIn("Lenny: Welcome Brian.", docs[0]["raw_content"])

    def test_load_json_transcript(self):
        file_path = Path(self.temp_dir) / "shreyas-doshi.json"
        data = {
            "episode_id": "ep-088",
            "episode_title": "Shreyas Doshi on High Impact Product Management",
            "guest": "Shreyas Doshi",
            "source_url": "https://www.lennysnewsletter.com/p/shreyas-doshi",
            "transcript": "Lenny: Shreyas, tell us about the LNO framework.\n\nShreyas: Leverage, Neutral, Overhead."
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f)

        docs = list(self.loader.load_all())
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["episode_id"], "ep-088")
        self.assertEqual(docs[0]["guest"], "Shreyas Doshi")
        self.assertIn("LNO framework", docs[0]["raw_content"])

    def test_skip_malformed_or_empty(self):
        # Empty file
        empty_file = Path(self.temp_dir) / "empty.md"
        with open(empty_file, "w", encoding="utf-8") as f:
            f.write("")

        # Corrupted JSON
        corrupted_file = Path(self.temp_dir) / "corrupt.json"
        with open(corrupted_file, "w", encoding="utf-8") as f:
            f.write("{ not valid json")

        docs = list(self.loader.load_all())
        self.assertEqual(len(docs), 0)


if __name__ == "__main__":
    unittest.main()
