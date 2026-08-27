"""
Vector Embedding Generators supporting Gemini Cloud, Ollama Local, and Deterministic Offline Providers.
"""
import abc
import hashlib
import json
import logging
import math
import os
import re
import urllib.request
import urllib.error
from typing import List, Optional

logger = logging.getLogger("backend.retrieval.embedder")

EMBEDDING_DIMENSION = 1536


class BaseEmbedder(abc.ABC):
    """
    Abstract interface for generating dense vector embeddings for chunks and search queries.
    """

    @property
    @abc.abstractmethod
    def dimension(self) -> int:
        pass

    @abc.abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding vector for a single text passage."""
        pass

    def embed_query(self, query: str) -> List[float]:
        """Generate embedding vector for a user search question / query."""
        return self.embed_text(query)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embedding vectors for a batch of text passages."""
        return [self.embed_text(t) for t in texts]


class DeterministicEmbedder(BaseEmbedder):
    """
    Generates high-dimensional (1536-dim), L2-normalized deterministic vector embeddings
    based on character n-grams and hashing. Ideal for zero-dependency offline runs, tests, and CI.
    """

    def __init__(self, dim: int = EMBEDDING_DIMENSION):
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_text(self, text: str) -> List[float]:
        if not text or not text.strip():
            return [0.0] * self._dim

        # Compute deterministic feature vector
        vec = [0.0] * self._dim
        # Tokenize and clean punctuation
        raw_tokens = text.lower().split()
        tokens = [re.sub(r"[^a-z0-9_-]", "", t) for t in raw_tokens]
        tokens = [t for t in tokens if len(t) > 1]

        for i, word in enumerate(tokens):
            h = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
            idx = h % self._dim
            vec[idx] += 2.0

        # Incorporate bigrams for phrase matching
        for i in range(len(tokens) - 1):
            bigram = f"{tokens[i]}_{tokens[i+1]}"
            h = int(hashlib.sha256(bigram.encode("utf-8")).hexdigest(), 16)
            idx = h % self._dim
            vec[idx] += 3.0

        # L2-normalize vector
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0.0:
            vec = [x / norm for x in vec]
        return vec


class GeminiEmbedder(BaseEmbedder):
    """
    Cloud vector embedder using Google Gemini Embedding API (text-embedding-004).
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "text-embedding-004"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model
        self._fallback = DeterministicEmbedder()

    @property
    def dimension(self) -> int:
        return EMBEDDING_DIMENSION

    def embed_text(self, text: str) -> List[float]:
        if not self.api_key or self.api_key == "MY_GEMINI_API_KEY":
            logger.warning("GEMINI_API_KEY is not set; falling back to deterministic embedder.")
            return self._fallback.embed_text(text)

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:embedContent?key={self.api_key}"
        payload = {
            "model": f"models/{self.model}",
            "content": {
                "parts": [{"text": text}]
            }
        }
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                values = data.get("embedding", {}).get("values", [])
                if values:
                    # Pad or truncate to standard dimension if necessary
                    if len(values) < self.dimension:
                        values = values + [0.0] * (self.dimension - len(values))
                    return values[:self.dimension]
        except Exception as e:
            logger.error(f"Gemini embedding API error: {e}. Using deterministic fallback.")
            return self._fallback.embed_text(text)

        return self._fallback.embed_text(text)


class OllamaEmbedder(BaseEmbedder):
    """
    Local vector embedder using Ollama /api/embeddings endpoint.
    """

    def __init__(self, base_url: Optional[str] = None, model: str = "nomic-embed-text"):
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.model = model
        self._fallback = DeterministicEmbedder()

    @property
    def dimension(self) -> int:
        return EMBEDDING_DIMENSION

    def embed_text(self, text: str) -> List[float]:
        url = f"{self.base_url}/api/embeddings"
        payload = {"model": self.model, "prompt": text}
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                emb = data.get("embedding", [])
                if emb:
                    if len(emb) < self.dimension:
                        emb = emb + [0.0] * (self.dimension - len(emb))
                    return emb[:self.dimension]
        except Exception as e:
            logger.debug(f"Ollama local embedder unavailable ({e}); falling back to deterministic embedder.")
            return self._fallback.embed_text(text)

        return self._fallback.embed_text(text)


def get_embedder(provider: str = "auto") -> BaseEmbedder:
    """
    Factory to return the appropriate embedder based on provider name or environment.
    """
    provider = provider.lower()
    if provider == "gemini":
        return GeminiEmbedder()
    elif provider == "ollama":
        return OllamaEmbedder()
    elif provider == "deterministic":
        return DeterministicEmbedder()

    # Auto-detection
    if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_API_KEY") != "MY_GEMINI_API_KEY":
        return GeminiEmbedder()
    return DeterministicEmbedder()
