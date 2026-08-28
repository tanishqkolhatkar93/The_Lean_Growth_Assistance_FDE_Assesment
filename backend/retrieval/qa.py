"""
Grounded Question & Answering (Q&A) Service.
Combines dense vector retrieval, relevance thresholding, evidence synthesis, and strict grounding rules.
"""
import logging
import os
import re
import time
from typing import Any, Dict, List, Optional
from backend.llm.provider import BaseLLMProvider, get_llm_provider
from backend.models.models import QAResponse, SearchResult
from backend.retrieval.embedder import DeterministicEmbedder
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
6. Follow-ups: Use the conversation history to resolve references and pronouns in follow-up questions, but never fabricate evidence for points raised earlier.
7. Professional Tone: Maintain an objective, concise, and structured tone tailored for product managers, growth leaders, and founders.
"""

# A small set of stopwords ignored when computing query/evidence term overlap for the
# out-of-scope relevance guard. The guard is intentionally lexical and conservative: it
# only declines when the question shares essentially none of its significant terms with
# the retrieved evidence, which reliably catches clearly out-of-scope queries (e.g. trivia /
# geography) while letting grounded product & growth questions through.
_RELEVANCE_GUARD_STOPWORDS = {
    "what", "which", "who", "when", "where", "why", "how", "is", "are", "was", "were",
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "with", "about",
    "do", "does", "did", "can", "could", "would", "should", "will", "tell", "me",
    "mean", "based", "lenny", "podcast", "podcasts", "from", "this", "that", "these",
    "those", "it", "its", "be", "been", "being", "at", "by", "as", "if", "than",
    "then", "your", "you", "their", "they", "there", "please", "explain", "answer",
}

# A query is treated as out-of-scope unless the majority of its significant terms
# are present in the retrieved evidence. This reliably rejects clearly irrelevant
# queries (e.g. "What is the capital of the USA?" where only a coincidental term
# like "USA" appears) while letting grounded product & growth questions through.
_relevance_guard_majority = True


def _significant_terms(text: str) -> List[str]:
    """Extract lowercase, alphanumeric terms (length > 2) excluding common stopwords."""
    tokens = re.findall(r"[a-z][a-z0-9_-]{2,}", (text or "").lower())
    return [
        t for t in tokens
        if t not in _RELEVANCE_GUARD_STOPWORDS and not t.isdigit()
    ]


def _stem(term: str) -> str:
    """A tiny, conservative English stemmer used only for relevance-guard term matching.

    Strips common inflectional suffixes so that related word forms compare equal. Kept
    intentionally simple and shape-preserving (never collapses unrelated words) to avoid
    weakening the out-of-scope guard with over-aggressive matching.
    """
    if len(term) <= 4:
        return term
    for suffix in ("ing", "ies", "es", "s", "ed"):
        if term.endswith(suffix) and len(term) - len(suffix) >= 3:
            base = term[: -len(suffix)]
            # "ies" -> "y" (e.g. stories -> story); other suffixes -> drop suffix.
            if suffix == "ies":
                return base + "y"
            return base
    return term


def _relevance_guard_active() -> bool:
    """Whether the out-of-scope retrieval relevance guard is enabled (default: on)."""
    return os.getenv("RETRIEVAL_RELEVANCE_GUARD", "true").lower() in ("true", "1", "yes", "on")


def _check_out_of_scope(query: str, chunks: List[SearchResult], strict: bool) -> bool:
    """
    Return True when the query should be treated as out-of-scope (insufficient evidence).

    Determines whether the retrieved evidence genuinely addresses the question by
    checking how many of the query's significant terms appear (verbatim or via a simple
    stem) in the retrieved chunks.

    `strict` selects the decision rule based on the active embedder:

    - strict=True (DeterministicEmbedder, demo/tests): decline unless a bare MAJORITY of
      the significant terms match. Here lexical overlap mirrors relevance (the embedder
      is n-gram based), which reliably catches coincidental token matches such as asking
      for the US capital and matching a chunk that merely mentions "USA".

    - strict=False (semantic embedders: Gemini/Ollama): decline only when the query
      shares essentially ZERO significant terms with the evidence. Semantic retrieval
      already returns genuinely relevant chunks whose wording often differs from the
      query (synonyms / paraphrase), so a majority lexical rule would wrongly reject
      legitimate in-domain questions (e.g. "How can a company improve product-led growth
      retention?"). A zero-overlap threshold still catches pure out-of-scope trivia.
    """
    if not chunks or not query:
        return False
    query_terms = _significant_terms(query)
    if not query_terms:
        # Nothing meaningful to match against; do not second-guess retrieval.
        return False

    evidence_text = " ".join(
        c.content for c in chunks if getattr(c, "content", None)
    ).lower()
    if not evidence_text:
        return True

    # Build the set of evidence stems alongside the raw evidence text. Matching against
    # stems makes the guard robust to common English inflections (e.g. a query term
    # "loops" should match evidence that says "loop", and "grows" should match "growth").
    evidence_stems = {_stem(w) for w in re.findall(r"[a-z][a-z0-9_-]{2,}", evidence_text)}

    def _term_matches(term: str) -> bool:
        if term in evidence_text:
            return True
        return _stem(term) in evidence_stems

    matched = sum(1 for t in query_terms if _term_matches(t))
    # strict: require a majority match; lenient: require at least one significant match.
    out_of_scope = (matched * 2 <= len(query_terms)) if strict else (matched == 0)
    logger.debug(
        f"Relevance guard (strict={strict}): query terms matched {matched}/{len(query_terms)} -> "
        f"out_of_scope={out_of_scope}"
    )
    return out_of_scope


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
        # The out-of-scope guard uses a strict majority-of-terms rule for the
        # DeterministicEmbedder (demo/tests), where lexical overlap mirrors relevance,
        # and a lenient zero-overlap rule for semantic embedders (Gemini/Ollama), whose
        # retrieved evidence is already genuinely relevant even when wording differs.
        self._guard_strict = isinstance(self.retriever.embedder, DeterministicEmbedder)

    def answer_question(
        self,
        question: str,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
        guest_filter: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> QAResponse:
        """
        Executes the full Grounded Q&A pipeline for a user question.

        `history` is an optional list of prior messages [{role, content}] used to
        enrich retrieval for follow-up questions and provide session context.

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

        # Build a history-aware retrieval query: if prior turns exist, surface the most
        # recent user turns so follow-ups (pronouns / implicit references) resolve correctly.
        history = history or []
        recent_user_turns = [
            h.get("content", "") for h in history if h.get("role") == "user" and h.get("content")
        ][-3:]
        if recent_user_turns:
            context_prefix = " ".join(recent_user_turns)
            retrieval_query = f"{context_prefix} {clean_question}".strip()
        else:
            retrieval_query = clean_question

        # 1. Retrieve top-k relevant chunks passing relevance threshold
        t_retrieval_start = time.time()
        retrieved_chunks: List[SearchResult] = self.retriever.retrieve(
            query=retrieval_query,
            top_k=k,
            relevance_threshold=thresh,
            guest_filter=guest_filter,
        )
        retrieval_latency_ms = (time.time() - t_retrieval_start) * 1000.0

        # 2. Empty Retrieval / Out-of-Scope Handling
        # Decline (grounded=False, no sources) when either:
        #   a) no chunks passed the similarity threshold, or
        #   b) the relevance guard detects the question is out-of-scope (the retrieved
        #      chunks share essentially none of the significant terms).
        #
        # The guard runs on EVERY turn (not just first-turn) because the app always
        # sends session history for each message, and out-of-scope trivia must be
        # declined regardless of turn number. To preserve multi-turn recall, the guard
        # is evaluated against the history-aware retrieval query rather than the bare
        # question: for a follow-up, the prepended prior user turns supply the terms that
        # legitimately match the (context-enriched) retrieved evidence, so pronoun /
        # implicit-reference follow-ups are not over-declined. Strictness is governed by
        # the active embedder (see _check_out_of_scope).
        out_of_scope = (
            _relevance_guard_active()
            and _check_out_of_scope(retrieval_query, retrieved_chunks, strict=self._guard_strict)
        )
        if not retrieved_chunks or out_of_scope:
            reason = (
                "No relevant episode transcripts met the relevance threshold."
                if not retrieved_chunks
                else "The retrieved episodes do not provide evidence relevant to the question."
            )
            logger.info(
                f"Declining question '{clean_question}' (chunks={len(retrieved_chunks)}, "
                f"out_of_scope={out_of_scope})"
            )
            return QAResponse(
                answer=(
                    "Based on Lenny's Podcast transcripts in the current database, there is insufficient "
                    f"evidence to answer this question. {reason}"
                ),
                sources=[],
                grounded=False,
                query=clean_question,
                model=self.llm.provider_name,
                retrieval_count=0 if not retrieved_chunks else len(retrieved_chunks),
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

        # 3b. Build optional conversation history context
        history_context = ""
        if history:
            history_lines = []
            for h in history[-6:]:
                role_label = "User" if h.get("role") == "user" else "Assistant"
                history_lines.append(f"{role_label}: {h.get('content', '')}")
            history_context = "Conversation history:\n" + "\n".join(history_lines) + "\n\n"

        # 4. Construct Prompt
        user_prompt = (
            f"{history_context}"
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
