"""
Tests for TranscriptCleaner.
"""
import unittest
from backend.retrieval.cleaner import TranscriptCleaner


class TestTranscriptCleaner(unittest.TestCase):
    def setUp(self):
        self.cleaner = TranscriptCleaner(remove_sponsors=True, remove_timestamps=True)

    def test_remove_timestamps(self):
        raw = "[00:01:23] Lenny: Welcome to the podcast. (02:45) We're discussing product growth."
        cleaned = self.cleaner.clean(raw)
        self.assertNotIn("00:01:23", cleaned)
        self.assertNotIn("02:45", cleaned)
        self.assertIn("Lenny: Welcome to the podcast.", cleaned)
        self.assertIn("We're discussing product growth.", cleaned)

    def test_remove_sponsor_blocks(self):
        raw = (
            "Lenny: Today's episode is sponsored by Linear. Visit linear.app to get 20% off your team plan.\n\n"
            "Lenny: Let's welcome our guest Brian Chesky.\n\n"
            "Brian: Thanks Lenny, happy to be here."
        )
        cleaned = self.cleaner.clean(raw)
        self.assertNotIn("Visit linear.app to get 20% off", cleaned)
        self.assertIn("Brian: Thanks Lenny, happy to be here.", cleaned)

    def test_normalize_speaker_prefixes(self):
        raw = "**Lenny Rachitsky:** Welcome.\n\n**Brian Chesky:** Great to be here."
        cleaned = self.cleaner.clean(raw)
        self.assertIn("Lenny Rachitsky: Welcome.", cleaned)
        self.assertIn("Brian Chesky: Great to be here.", cleaned)
        self.assertNotIn("**Lenny Rachitsky:**", cleaned)

    def test_remove_audio_artifacts(self):
        raw = "Lenny: That's hilarious [laughter] and fascinating [applause]. [music]"
        cleaned = self.cleaner.clean(raw)
        self.assertNotIn("[laughter]", cleaned)
        self.assertNotIn("[applause]", cleaned)
        self.assertNotIn("[music]", cleaned)
        self.assertIn("That's hilarious and fascinating", cleaned)

    def test_empty_and_whitespace(self):
        self.assertEqual(self.cleaner.clean(""), "")
        self.assertEqual(self.cleaner.clean("   \n\n\t  "), "")


if __name__ == "__main__":
    unittest.main()
