"""
Transcript Cleaner: Sanitizes audio transcripts, removes sponsor ads, normalizes timestamps and speaker formatting.
"""
import re
import logging
from typing import Optional

logger = logging.getLogger("backend.retrieval.cleaner")

# Regex patterns for common transcript noise
TIMESTAMP_REGEX = re.compile(
    r"(?:\[|\()?(?:\d{1,2}:)?\d{2}:\d{2}(?::\d{2})?(?:\]|\))?",
    re.IGNORECASE
)

# Common sponsor blocks in podcast transcripts
SPONSOR_PATTERNS = [
    re.compile(r"(?i)\b(?:brought to you by|today['’]s episode is sponsored by|a quick word from our sponsor|thanks to our sponsor)\b.*?(?=\n\n|\n[A-Z][a-z]+:|\Z)", re.DOTALL),
    re.compile(r"(?i)\b(?:visit [a-z0-9\.\-_/]+ to get \d+% off|use code [A-Z0-9]+ at checkout)\b.*?(?=\n\n|\n[A-Z][a-z]+:|\Z)", re.DOTALL),
]

# Audio artifacts and music markers
AUDIO_ARTIFACT_REGEX = re.compile(
    r"\[(?:music|applause|laughter|crosstalk|cheering|outro|intro music|ad break)\]",
    re.IGNORECASE
)

# Normalizing speaker bold prefixes e.g. "**Lenny:**" or "**Lenny**:" or "*Lenny:*"
SPEAKER_PREFIX_REGEX = re.compile(r"^\*{1,2}([A-Za-z\s\.\-]+?)(?:\*{1,2}:|:\*{1,2})", re.MULTILINE)


class TranscriptCleaner:
    """
    Cleans raw podcast transcripts by removing non-semantic artifacts while preserving
    speaker dialogue flow and core product/growth insights.
    """

    def __init__(self, remove_sponsors: bool = True, remove_timestamps: bool = True):
        self.remove_sponsors = remove_sponsors
        self.remove_timestamps = remove_timestamps

    def clean(self, raw_text: str) -> str:
        """
        Cleans the input transcript text. Returns a cleaned, normalized string.
        """
        if not raw_text or not raw_text.strip():
            return ""

        text = raw_text

        # 1. Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # 2. Remove audio stage directions ([music], [laughter], etc.)
        text = AUDIO_ARTIFACT_REGEX.sub("", text)

        # 3. Remove timestamps if configured
        if self.remove_timestamps:
            text = TIMESTAMP_REGEX.sub("", text)

        # 4. Remove sponsor / ad segments
        if self.remove_sponsors:
            for pattern in SPONSOR_PATTERNS:
                text = pattern.sub("", text)

        # 5. Normalize speaker bold formatting
        text = SPEAKER_PREFIX_REGEX.sub(r"\1:", text)

        # 6. Normalize whitespace: reduce multi-spaces, fix spacing before punctuation, trim lines
        lines = text.split("\n")
        cleaned_lines = []
        consecutive_empty = 0

        for line in lines:
            # Collapse multiple inline spaces
            line = re.sub(r"[ \t]+", " ", line).strip()
            # Clean spaces before punctuation caused by artifact removal (e.g., "word ." -> "word.")
            line = re.sub(r"\s+([,\.\?\!])", r"\1", line)

            if not line:
                consecutive_empty += 1
                if consecutive_empty <= 1:
                    cleaned_lines.append("")
            else:
                consecutive_empty = 0
                cleaned_lines.append(line)

        cleaned_text = "\n".join(cleaned_lines).strip()
        return cleaned_text
