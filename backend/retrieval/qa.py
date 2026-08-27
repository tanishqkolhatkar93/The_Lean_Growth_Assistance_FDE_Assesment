"""
Grounded Question & Answering (Q&A) Service.
Combines dense vector retrieval, relevance thresholding, evidence synthesis, and strict grounding rules.
"""
import logging
import time
from typing import Any, Dict, List, Optional
from backend.llm.provider import BaseLLMProvider, get_llm_provider
from backend.models.models import QAResponse, SearchResult
from backend.retrieval.retriever import Retriever

logger = logging.getLogger("backend.retrieval.qa")

SYSTEM_GROUNDING_INSTRUCTION = """You are the Lenny Growth Assistant, an internal AI specialist for product and growth teams.
Your role is to answer user questions with accurate, actionable insights grounded strictly in transcript excerpts from Lenny's Podcast.

STRICT GROUNDING RULES:
1. Grounding: Base your answer strictly on the provided podcast transcript excerpts.
2. No Inventions: Do NOT invent or assume Lenny Rachitsky's personal opinions, nor those of any guest.
3. No Fabricated Citations: Never invent citations, episode numbers, or claims not present in the excerpts.
4. Attribution & Synthesis: Clearly attribute viewpoints and frameworks to the specific guest who stated them (e.g. "According to Brian Chesky...", "Elena Verna recommends..."). Clearly distinguish direct evidence from synthesis.
5. Insufficient Evidence: If the provided excerpts do not contain enough information to adequately answer the question, explicitly state: "Based on Lenny's Podcast transcripts in the current database, there is insufficient evidence to fully answer this question." Do not fill gaps with external training knowledge.
6. Professional Tone: Maintain an objective, concise, and structured tone tailored for product managers, growth leaders, and founders.
"""


class GroundedQAService:
    """
    Coordinates query retrieval, threshold verification, context formatting, and LLM answer generation.
    """

    def __init__(
        self,
        retriever: Optional[Retriever] = None,
        llm: Optional[BaseLLMProvider] = None,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
    ):
        self.retriever = retriever or Retriever()
        self.llm = llm or get_llm_provider("auto")
        self.top_k = top_k if top_k is not None else self.retriever.top_k
        self.relevance_threshold = relevance_threshold if relevance_threshold is not None else self.retriever.relevance_threshold

    def answer_question(
        self,
        question: str,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
        guest_filter: Optional[str] = None,
    ) -> QAResponse:
        """
        Executes the full Grounded Q&A pipeline for a user question.

        Returns:
            QAResponse with answer, source citations list, and groundedness flag.
        """
        clean_question = question.strip() if question else ""
        if not clean_question:
            return QAResponse(
                answer="Please provide a product or growth question to search Lenny's Podcast knowledge base.",
                sources=[],
                grounded=False,
                query="",
                model=self.llm.provider_name,
                retrieval_count=0,
            )

        k = top_k if top_k is not None else self.top_k
        thresh = relevance_threshold if relevance_threshold is not None else self.relevance_threshold

        # 1. Retrieve top-k relevant chunks passing relevance threshold
        t_retrieval_start = time.time()
        retrieved_chunks: List[SearchResult] = self.retriever.retrieve(
            query=clean_question,
            top_k=k,
            relevance_threshold=thresh,
            guest_filter=guest_filter,
        )
        retrieval_latency_ms = (time.time() - t_retrieval_start) * 1000.0

        # 2. Empty Retrieval Handling
        if not retrieved_chunks:
            logger.info(f"No relevant chunks found for question: '{clean_question}'")
            return QAResponse(
                answer=(
                    "Based on Lenny's Podcast transcripts in the current database, there is insufficient "
                    "evidence to answer this question. No relevant episode transcripts met the relevance threshold."
                ),
                sources=[],
                grounded=False,
                query=clean_question,
                model=self.llm.provider_name,
                retrieval_count=0,
                retrieval_latency_ms=retrieval_latency_ms,
                llm_latency_ms=0.0,
            )

        # 3. Format Evidence Context
        evidence_sections = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            sec = (
                f"[Source {i}: {chunk.guest} - \"{chunk.episode_title}\" "
                f"(Relevance: {chunk.similarity_score:.2f})]\n{chunk.content}"
            )
            evidence_sections.append(sec)

        evidence_context = "\n\n".join(evidence_sections)

        # 4. Construct Prompt
        user_prompt = (
            f"Evidence from Lenny's Podcast transcripts:\n\n"
            f"{evidence_context}\n\n"
            f"---\n"
            f"Question: {clean_question}\n\n"
            f"Please synthesize an accurate, well-structured answer strictly based on the transcript evidence above. "
            f"Explicitly mention guest names and episode contexts where relevant."
        )

        # 5. Generate Grounded Answer via LLM Provider
        t_llm_start = time.time()
        generated_answer = self.llm.generate(
            prompt=user_prompt,
            system_instruction=SYSTEM_GROUNDING_INSTRUCTION,
            temperature=0.2,
        )
        llm_latency_ms = (time.time() - t_llm_start) * 1000.0

        # 6. Format Structured Source Citations
        sources = [
            {
                "document_id": chunk.document_id,
                "episode_title": chunk.episode_title,
                "guest": chunk.guest,
                "source_url": chunk.source_url,
                "relevance": round(chunk.similarity_score, 2),
            }
            for chunk in retrieved_chunks
        ]

        # Deduplicate sources while preserving highest relevance
        unique_sources = []
        seen_keys = set()
        for src in sources:
            key = (src["document_id"], src["guest"])
            if key not in seen_keys:
                seen_keys.add(key)
                unique_sources.append(src)

        return QAResponse(
            answer=generated_answer,
            sources=unique_sources,
            grounded=True,
            query=clean_question,
            model=self.llm.provider_name,
            retrieval_count=len(retrieved_chunks),
            retrieval_latency_ms=retrieval_latency_ms,
            llm_latency_ms=llm_latency_ms,
        )
