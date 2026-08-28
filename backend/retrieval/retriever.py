"""
Retriever layer for vector similarity search, Top-K retrieval, relevance filtering, and source metadata propagation.
"""
import logging
import os
from typing import Any, Dict, List, Optional
from backend.db.repository import TranscriptRepository
from backend.models.models import SearchResult, SourceCitation
from backend.retrieval.embedder import BaseEmbedder, get_embedder

logger = logging.getLogger("backend.retrieval.retriever")

DEFAULT_TOP_K = 5
# The runtime default relevance threshold (cosine similarity). .env's
# RETRIEVAL_THRESHOLD is honored when set; otherwise this value applies.
#
# NOTE (trade-off): the keyless demo uses the DeterministicEmbedder, whose score
# distribution is heavily compressed (genuine matches fall roughly in 0.02-0.35,
# and even clearly in-domain queries can score as low as ~0.05) — any meaningful
# absolute threshold would reject valid grounded answers. We therefore keep a
# permissive default of 0.01 (it only filters out true non-matches) and rely on the
# retrieval relevance guard (backend/retrieval/qa.py), which is the primary defense,
# to decline out-of-scope queries. Operators with calibrated cloud embeddings
# (Gemini) can raise this via RETRIEVAL_THRESHOLD (e.g. 0.35).
DEFAULT_RELEVANCE_THRESHOLD = 0.01


class Retriever:
    """
    Retrieves semantically relevant transcript chunks for user queries using pgvector / dense vector similarity.
    Applies relevance thresholding, top-k ranking, and source metadata propagation.
    """

    def __init__(
        self,
        repository: Optional[TranscriptRepository] = None,
        embedder: Optional[BaseEmbedder] = None,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
    ):
        self.repository = repository or TranscriptRepository()
        self.embedder = embedder or get_embedder("auto")
        # Honor explicit args first, then .env configuration (TOP_K, RETRIEVAL_THRESHOLD),
        # then code defaults. This makes operator-set values actually take effect.
        try:
            env_top_k = int(os.getenv("TOP_K", ""))
        except (TypeError, ValueError):
            env_top_k = DEFAULT_TOP_K
        try:
            env_threshold = float(os.getenv("RETRIEVAL_THRESHOLD", ""))
        except (TypeError, ValueError):
            env_threshold = DEFAULT_RELEVANCE_THRESHOLD
        self.top_k = top_k if top_k is not None else env_top_k
        self.relevance_threshold = (
            relevance_threshold if relevance_threshold is not None else env_threshold
        )

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
        guest_filter: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Retrieves top-k relevant transcript chunks passing the relevance threshold.
        
        Args:
            query: The user's question or search query string.
            top_k: Optional override for number of chunks to return (defaults to self.top_k).
            relevance_threshold: Optional minimum cosine similarity cutoff (defaults to self.relevance_threshold).
            guest_filter: Optional guest name to filter search results.
            
        Returns:
            List of SearchResult objects matching criteria, sorted by descending relevance.
        """
        if not query or not query.strip():
            logger.debug("Empty query provided to retriever. Returning empty list.")
            return []

        k = top_k if top_k is not None else self.top_k
        threshold = relevance_threshold if relevance_threshold is not None else self.relevance_threshold

        # Over-fetch slightly to allow threshold filtering while still achieving target top_k
        fetch_k = max(k * 2, 10)

        # 1. Generate query vector embedding
        query_embedding = self.embedder.embed_query(query.strip())

        # 2. Similarity search in pgvector / repository
        raw_results = self.repository.search_similar(
            query_embedding=query_embedding,
            top_k=fetch_k,
            guest_filter=guest_filter,
        )

        if not raw_results:
            logger.info(f"Zero chunks found in database for query: '{query}'")
            return []

        # 3. Filter by relevance threshold and sort descending
        filtered_results: List[SearchResult] = []
        for res in raw_results:
            if res.similarity_score >= threshold:
                filtered_results.append(res)
            else:
                logger.debug(
                    f"Filtered out chunk {res.chunk_id} (score {res.similarity_score:.4f} < threshold {threshold})"
                )

        # 4. Sort strictly descending by similarity_score and cap at top_k
        filtered_results.sort(key=lambda r: r.similarity_score, reverse=True)
        top_results = filtered_results[:k]

        logger.info(
            f"Query '{query}' retrieved {len(top_results)} chunks (from {len(raw_results)} candidates, threshold={threshold})"
        )
        return top_results

    def retrieve_citations(
        self,
        query: str,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
        guest_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Helper method returning structured source citations formatted for API responses.
        """
        results = self.retrieve(
            query=query,
            top_k=top_k,
            relevance_threshold=relevance_threshold,
            guest_filter=guest_filter,
        )
        citations = []
        for r in results:
            citations.append({
                "document_id": r.document_id,
                "episode_title": r.episode_title,
                "guest": r.guest,
                "source_url": r.source_url,
                "relevance": round(r.similarity_score, 2),
            })
        return citations
