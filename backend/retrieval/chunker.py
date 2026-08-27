"""
Transcript Chunker: Breaks transcripts into overlapping semantic dialogue chunks with preserved metadata.
"""
import hashlib
import logging
import re
from typing import Any, Dict, List, Optional
from backend.models.models import TranscriptChunk, TranscriptDocument
from backend.retrieval.metadata import MetadataExtractor

logger = logging.getLogger("backend.retrieval.chunker")


class TranscriptChunker:
    """
    Splits transcript text into overlapping chunks, prioritizing speaker turn and paragraph boundaries.
    Preserves all episode source metadata on every chunk.
    """

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than 0")
        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative")
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(self, document: TranscriptDocument) -> List[TranscriptChunk]:
        """
        Splits a TranscriptDocument into an ordered list of TranscriptChunks.
        """
        text = document.cleaned_content or document.raw_content
        if not text or not text.strip():
            logger.warning(f"Document {document.document_id} has no text to chunk.")
            return []

        # 1. Break into atomic semantic paragraphs / speaker turns
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [text.strip()]

        chunks: List[TranscriptChunk] = []
        current_words: List[str] = []
        current_paragraphs: List[str] = []
        chunk_index = 0

        for para in paragraphs:
            para_words = para.split()
            if not para_words:
                continue

            # If adding this paragraph exceeds chunk_size and we already have content
            if len(current_words) + len(para_words) > self.chunk_size and current_words:
                # Emit current chunk
                chunk_text = "\n\n".join(current_paragraphs).strip()
                chunks.append(self._create_chunk(document, chunk_text, chunk_index))
                chunk_index += 1

                # Calculate overlap: take the last `chunk_overlap` words
                if self.chunk_overlap > 0:
                    overlap_words = current_words[-self.chunk_overlap:]
                    # Retain last paragraph or partial overlap
                    current_words = overlap_words + para_words
                    current_paragraphs = [" ".join(overlap_words), para]
                else:
                    current_words = list(para_words)
                    current_paragraphs = [para]
            else:
                current_words.extend(para_words)
                current_paragraphs.append(para)

        # Emit the final remaining chunk
        if current_paragraphs:
            chunk_text = "\n\n".join(current_paragraphs).strip()
            if chunk_text:
                chunks.append(self._create_chunk(document, chunk_text, chunk_index))

        return chunks

    def _create_chunk(self, doc: TranscriptDocument, content: str, chunk_index: int) -> TranscriptChunk:
        chunk_id = MetadataExtractor.generate_chunk_id(doc.document_id, chunk_index)
        content_hash = MetadataExtractor.compute_hash(content)
        token_count = len(content.split())
        speakers = MetadataExtractor.extract_speakers(content)

        chunk_meta = {
            **doc.metadata,
            "chunk_speakers": speakers,
            "chunk_index": chunk_index,
            "token_count": token_count,
        }

        return TranscriptChunk(
            chunk_id=chunk_id,
            document_id=doc.document_id,
            episode_id=doc.episode_id,
            episode_title=doc.episode_title,
            guest=doc.guest,
            source_url=doc.source_url,
            chunk_index=chunk_index,
            content=content,
            token_count=token_count,
            embedding=None,
            metadata=chunk_meta,
            content_hash=content_hash
        )
