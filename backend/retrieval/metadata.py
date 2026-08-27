"""
Metadata Extraction and Validation for Transcript Documents.
"""
import hashlib
import re
import uuid
import urllib.parse
import logging
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("backend.retrieval.metadata")


class MetadataExtractor:
    """
    Extracts and validates structured metadata from raw podcast transcripts.
    Guarantees deterministic document IDs and SHA-256 content hashing for idempotency.
    """

    @staticmethod
    def compute_hash(text: str) -> str:
        """
        Returns the SHA-256 hash of the normalized text content.
        """
        if not text:
            return ""
        # Normalize whitespace before hashing for robust idempotency
        normalized = " ".join(text.split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    @staticmethod
    def generate_document_id(episode_id: str, guest: Optional[str] = None) -> str:
        """
        Deterministically derives a document ID from the canonical episode identifier.
        """
        seed = f"lenny_transcript:{episode_id.lower().strip()}"
        if guest:
            seed += f":{guest.lower().strip()}"
        return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]

    @staticmethod
    def generate_chunk_id(document_id: str, chunk_index: int) -> str:
        """
        Generates a deterministic unique chunk ID.
        """
        return f"{document_id}_chk_{chunk_index:04d}"

    @classmethod
    def validate_source_url(cls, url: Optional[str]) -> str:
        """
        Validates the source URL. Does NOT fabricate fake URLs.
        If URL is missing or invalid, returns empty string.
        """
        if not url or not isinstance(url, str):
            return ""
        url = url.strip()
        try:
            parsed = urllib.parse.urlparse(url)
            if parsed.scheme in ("http", "https") and parsed.netloc:
                return url
        except Exception:
            pass
        return ""

    @classmethod
    def extract_speakers(cls, text: str) -> list[str]:
        """
        Extracts identified speaker names from transcript text.
        """
        speakers = set()
        for line in text.split("\n"):
            match = re.match(r"^([A-Z][A-Za-z\s\.\-]{1,30}):\s", line)
            if match:
                speaker_name = match.group(1).strip()
                if not any(stop in speaker_name.lower() for stop in ["http", "note", "transcript", "chapter", "timestamp"]):
                    speakers.add(speaker_name)
        return sorted(list(speakers))

    @classmethod
    def create_metadata_bundle(
        cls,
        episode_id: str,
        episode_title: str,
        guest: str,
        source_url: str,
        raw_text: str,
        cleaned_text: str,
        extra_fields: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Creates a complete verified metadata bundle.
        """
        validated_url = cls.validate_source_url(source_url)
        content_hash = cls.compute_hash(cleaned_text or raw_text)
        document_id = cls.generate_document_id(episode_id, guest)
        speakers = cls.extract_speakers(cleaned_text or raw_text)

        word_count = len((cleaned_text or raw_text).split())

        bundle = {
            "document_id": document_id,
            "episode_id": episode_id.strip(),
            "episode_title": episode_title.strip() or f"Episode: {guest}",
            "guest": guest.strip() or "Lenny's Guest",
            "source_url": validated_url,
            "content_hash": content_hash,
            "metadata": {
                "word_count": word_count,
                "speakers": speakers,
                **(extra_fields or {})
            }
        }
        return bundle
