"""
Transcript Loader: Discovers and loads transcripts from Markdown and JSON files in data/transcripts/.
"""
import os
import json
import re
import logging
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple

logger = logging.getLogger("backend.retrieval.loader")


class TranscriptLoader:
    """
    Scans a local directory for transcript files (.md, .json, .txt) and parses them
    into structured payloads ready for cleaning and metadata extraction.
    """

    def __init__(self, data_dir: str = "data/transcripts"):
        self.data_dir = Path(data_dir)

    def load_all(self) -> Generator[Dict[str, Any], None, None]:
        """
        Recursively discovers all valid transcript files and yields raw document dictionaries.
        """
        if not self.data_dir.exists():
            logger.warning(f"Transcript directory does not exist: {self.data_dir}")
            return

        file_paths = sorted(list(self.data_dir.rglob("*")))
        for path in file_paths:
            if path.is_file() and not path.name.startswith(".") and path.name not in ("README.md", "SCHEMA.md"):
                ext = path.suffix.lower()
                if ext in (".md", ".markdown"):
                    doc = self._parse_markdown(path)
                    if doc:
                        yield doc
                elif ext == ".json":
                    doc = self._parse_json(path)
                    if doc:
                        yield doc
                elif ext == ".txt":
                    doc = self._parse_text(path)
                    if doc:
                        yield doc

    def _parse_markdown(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            if not content.strip():
                logger.warning(f"Skipping empty markdown file: {path}")
                return None

            frontmatter, body = self._extract_frontmatter(content)

            # Derive fallbacks from file name/parent folder if not in frontmatter
            default_ep_id = path.stem if path.stem != "transcript" else path.parent.name
            episode_id = frontmatter.get("episode_id", default_ep_id)
            guest = frontmatter.get("guest", self._guess_guest(path, body))
            episode_title = frontmatter.get("episode_title") or frontmatter.get("title") or self._extract_first_heading(body) or f"Episode with {guest}"
            source_url = frontmatter.get("source_url") or frontmatter.get("url") or ""

            extra_meta = {k: v for k, v in frontmatter.items() if k not in ("episode_id", "guest", "episode_title", "title", "source_url", "url")}
            extra_meta["file_path"] = str(path)

            return {
                "episode_id": str(episode_id),
                "episode_title": str(episode_title),
                "guest": str(guest),
                "source_url": str(source_url),
                "raw_content": body,
                "extra_metadata": extra_meta
            }
        except Exception as e:
            logger.error(f"Failed to parse markdown file {path}: {e}")
            return None

    def _parse_json(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, dict):
                logger.warning(f"JSON file {path} does not contain an object; skipping.")
                return None

            raw_text = data.get("transcript") or data.get("content") or data.get("text") or ""
            if not raw_text or not str(raw_text).strip():
                logger.warning(f"JSON file {path} contains no transcript text; skipping.")
                return None

            default_ep_id = path.stem
            episode_id = data.get("episode_id", default_ep_id)
            guest = data.get("guest") or "Unknown Guest"
            episode_title = data.get("episode_title") or data.get("title") or f"Episode: {guest}"
            source_url = data.get("source_url") or data.get("url") or ""

            extra_meta = data.get("metadata", {})
            if not isinstance(extra_meta, dict):
                extra_meta = {"raw_metadata": extra_meta}
            extra_meta["file_path"] = str(path)
            if "publication_date" in data:
                extra_meta["publication_date"] = data["publication_date"]
            if "topics" in data:
                extra_meta["topics"] = data["topics"]

            return {
                "episode_id": str(episode_id),
                "episode_title": str(episode_title),
                "guest": str(guest),
                "source_url": str(source_url),
                "raw_content": str(raw_text),
                "extra_metadata": extra_meta
            }
        except Exception as e:
            logger.error(f"Failed to parse JSON file {path}: {e}")
            return None

    def _parse_text(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            if not content.strip():
                logger.warning(f"Skipping empty text file: {path}")
                return None

            episode_id = path.stem
            guest = episode_id.replace("-", " ").title()
            episode_title = f"Episode: {guest}"

            return {
                "episode_id": episode_id,
                "episode_title": episode_title,
                "guest": guest,
                "source_url": "",
                "raw_content": content,
                "extra_metadata": {"file_path": str(path)}
            }
        except Exception as e:
            logger.error(f"Failed to parse text file {path}: {e}")
            return None

    @staticmethod
    def _extract_frontmatter(content: str) -> Tuple[Dict[str, Any], str]:
        """
        Extracts YAML-like frontmatter between --- markers if present.
        """
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", content, re.DOTALL)
        if not match:
            return {}, content

        raw_fm, body = match.group(1), match.group(2)
        parsed_fm = {}
        for line in raw_fm.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                key, val = line.split(":", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                parsed_fm[key] = val

        return parsed_fm, body

    @staticmethod
    def _extract_first_heading(text: str) -> Optional[str]:
        match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def _guess_guest(path: Path, body: str) -> str:
        # Check if parent folder or stem has a name format
        name_candidate = path.stem if path.stem != "transcript" else path.parent.name
        cleaned_candidate = name_candidate.replace("-", " ").replace("_", " ").title()
        return cleaned_candidate
