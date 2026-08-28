"""
Specialized skills executing routed agent requests: QA, Ship30, and Artifact generation.
All skills depend exclusively on the BaseLLMProvider abstraction and Retriever.
"""
import html
import logging
import re
import time
from typing import Any, Dict, List, Optional

from backend.llm.provider import BaseLLMProvider
from backend.models.agent_models import AgentResponse, RouteType
from backend.retrieval.qa import GroundedQAService
from backend.retrieval.retriever import Retriever
from backend.security.sanitizer import sanitize_html_artifact

logger = logging.getLogger("backend.agent.skills")

# Dedicated system instructions for Ship 30 for 30 essay generation
SHIP30_SYSTEM_PROMPT = """You are an elite ghostwriter, executive editor, and product growth strategist specializing in Nicolas Cole and Dickie Bush's "Ship 30 for 30" writing methodology.

Your mission is to craft a comprehensive, high-impact Atomic Essay (~1,250 words) on the given topic, strictly grounded in the provided transcript excerpts from Lenny's Podcast.

WRITING PRINCIPLES & STRUCTURAL SPECIFICATIONS:
1. Strong, Magnetic Hook (The 1-3-1 or Headline + Lead):
   - Start with an undeniable tension, counterintuitive truth, or industry misconception.
   - Open with a crisp, punchy opening paragraph stating the high stakes.

2. Clear Narrative Progression:
   - Organize logically into 3-5 major pillars or distinct thematic sections.
   - Use clear, descriptive Markdown Headings (H2 `##` and H3 `###`).
   - Transition smoothly between strategic paradigms, operational tactical realities, and real-world executive examples.

3. Scannability & Visual Rhythm:
   - Use concise paragraphs (1-3 sentences).
   - Use bullet points (`*` or `-`) and numbered frameworks where useful.
   - Use selective **bold emphasis** to highlight core principles, metrics, and turning-point realizations.

4. Specific Practical Takeaways & Frameworks:
   - Detail concrete actionable steps, mental models, and operating heuristics.
   - Explicitly cite the insights and frameworks of the guests who stated them (e.g. Casey Winters, Brian Chesky, Elena Verna, Shreyas Doshi, etc.).

5. Memorable, Useful Conclusion:
   - Summarize the transformation with a dedicated "The Core Takeaway" or "The Bottom Line" section.
   - Provide an actionable parting challenge or diagnostic question for the operator.

STRICT GROUNDING DIRECTIVE:
- Ground every key claim, framework, metric, and anecdote strictly in the provided podcast transcript evidence.
- Do NOT fabricate outside quotes, episodes, or facts not supported by the evidence.
- Output clean, valid Markdown formatting.
"""

# Dedicated system instructions for Artifact generation
ARTIFACT_SYSTEM_PROMPT = """You are an expert product design and UI engineer.
Your task is to generate a clean, self-contained HTML component or Markdown comparison table summarizing transcript insights from Lenny's Podcast.

OUTPUT SPECIFICATIONS:
- If HTML is requested: Output a self-contained, beautifully styled HTML snippet wrapped in `<div class="lenny-artifact">...</div>`. Use clean CSS styling, responsive grid/flex layouts, modern card containers, and semantic typography. Do NOT include `<script>` tags or external remote scripts.
- If Markdown Table or Matrix is requested: Output a structured Markdown table or comparison matrix with clear columns (e.g. Framework / Guest / Core Mechanism / Tactical Application).
- Grounding: Base all frameworks, guest attributions, and comparisons strictly on the retrieved podcast transcript excerpts.
"""



class QASkill:
    """
    Skill for answering product/growth questions with grounded citations.
    Supports multi-turn context via an optional conversation history.
    """

    def __init__(self, qa_service: GroundedQAService):
        self.qa_service = qa_service

    def execute(
        self,
        query: str,
        guest_filter: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> AgentResponse:
        qa_res = self.qa_service.answer_question(
            query,
            guest_filter=guest_filter,
            history=history,
        )
        return AgentResponse(
            route=RouteType.QA,
            content=qa_res.answer,
            sources=qa_res.sources,
            grounded=qa_res.grounded,
            model=qa_res.model or "unknown",
            metadata={
                "query": query,
                "retrieval_count": qa_res.retrieval_count,
                "retrieval_latency_ms": qa_res.retrieval_latency_ms,
                "llm_latency_ms": qa_res.llm_latency_ms,
                "context_turns": len(history or []),
            },
        )


class Ship30Skill:
    """
    Skill for transforming podcast transcript knowledge into Ship 30 for 30 Atomic Essays.
    """

    def __init__(self, retriever: Retriever, llm: BaseLLMProvider):
        self.retriever = retriever
        self.llm = llm

    def execute(
        self,
        query: str,
        topic: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> AgentResponse:
        search_topic = topic or query
        # Enrich the search topic with recent user context for follow-up essays
        if history:
            recent_user = " ".join(
                h.get("content", "") for h in history if h.get("role") == "user" and h.get("content")
            )[-3:]
            if recent_user:
                search_topic = f"{recent_user} {search_topic}".strip()
        t_ret_start = time.time()
        chunks = self.retriever.retrieve(query=search_topic, top_k=5)
        ret_latency_ms = (time.time() - t_ret_start) * 1000.0

        if not chunks:
            return AgentResponse(
                route=RouteType.SHIP30,
                content="Based on Lenny's Podcast transcripts in the database, there is insufficient evidence to write a Ship 30 essay on this topic.",
                sources=[],
                grounded=False,
                model=self.llm.provider_name,
                artifact_type="ship30_atomic_essay",
                metadata={
                    "topic": search_topic,
                    "retrieval_count": 0,
                    "retrieval_latency_ms": ret_latency_ms,
                    "llm_latency_ms": 0.0,
                },
            )

        # Build context
        evidence_sections = [
            f"[Source {i}: {c.guest} - \"{c.episode_title}\"]\n{c.content}"
            for i, c in enumerate(chunks, 1)
        ]
        context = "\n\n".join(evidence_sections)

        prompt = (
            f"Transcript Evidence from Lenny's Podcast:\n\n{context}\n\n"
            f"---\n"
            f"Topic for Ship 30 Essay: {search_topic}\n\n"
            f"Write a high-impact, grounded Atomic Essay of approximately 1,250 words following the Ship 30 framework. "
            f"Open with a strong magnetic hook, build a clear narrative progression across 3-5 themed sections with "
            f"descriptive Markdown H2/H3 headings, use bullets and selective **bold emphasis** for scannability, "
            f"include specific practical takeaways and guest-attributed frameworks, and close with a memorable "
            f"'The Core Takeaway' section. Ground every claim strictly in the transcript evidence above."
        )

        t_llm_start = time.time()
        essay = self.llm.generate(
            prompt=prompt,
            system_instruction=SHIP30_SYSTEM_PROMPT,
            temperature=0.3,
            max_tokens=2200,
            timeout=180.0,
        )
        llm_latency_ms = (time.time() - t_llm_start) * 1000.0

        sources = [
            {
                "document_id": c.document_id,
                "episode_title": c.episode_title,
                "guest": c.guest,
                "source_url": c.source_url,
                "relevance": round(c.similarity_score, 2),
            }
            for c in chunks
        ]

        return AgentResponse(
            route=RouteType.SHIP30,
            content=essay,
            sources=sources,
            grounded=True,
            model=self.llm.provider_name,
            artifact_type="markdown",
            metadata={
                "topic": search_topic,
                "skill": "ship30",
                "target_format": "markdown",
                "retrieval_count": len(chunks),
                "retrieval_latency_ms": ret_latency_ms,
                "llm_latency_ms": llm_latency_ms,
            },
        )



class ArtifactSkill:
    """
    Skill for generating rendered HTML/Markdown artifacts from podcast insights.
    """

    def __init__(self, retriever: Retriever, llm: BaseLLMProvider):
        self.retriever = retriever
        self.llm = llm

    def execute(
        self,
        query: str,
        target_format: str = "html",
        topic: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> AgentResponse:
        search_topic = topic or query
        if history:
            recent_user = " ".join(
                h.get("content", "") for h in history if h.get("role") == "user" and h.get("content")
            )[-3:]
            if recent_user:
                search_topic = f"{recent_user} {search_topic}".strip()
        t_ret_start = time.time()
        chunks = self.retriever.retrieve(query=search_topic, top_k=5)
        ret_latency_ms = (time.time() - t_ret_start) * 1000.0

        if not chunks:
            return AgentResponse(
                route=RouteType.ARTIFACT,
                content="<div class='error'>Insufficient transcript evidence to generate artifact.</div>",
                sources=[],
                grounded=False,
                model=self.llm.provider_name,
                artifact_type=f"{target_format}_artifact",
                metadata={
                    "topic": search_topic,
                    "retrieval_count": 0,
                    "retrieval_latency_ms": ret_latency_ms,
                    "llm_latency_ms": 0.0,
                },
            )

        evidence_sections = [
            f"[Source {i}: {c.guest} - \"{c.episode_title}\"]\n{c.content}"
            for i, c in enumerate(chunks, 1)
        ]
        context = "\n\n".join(evidence_sections)

        prompt = (
            f"Transcript Evidence from Lenny's Podcast:\n\n{context}\n\n"
            f"---\n"
            f"Artifact Request: {query}\n"
            f"Target Format: {target_format.upper()}\n\n"
            f"Generate a self-contained, beautifully formatted {target_format.upper()} artifact."
        )

        t_llm_start = time.time()
        raw_output = self.llm.generate(
            prompt=prompt,
            system_instruction=ARTIFACT_SYSTEM_PROMPT,
            temperature=0.2,
        )
        llm_latency_ms = (time.time() - t_llm_start) * 1000.0

        # Sanitize HTML to prevent XSS / malicious script injection
        clean_output = raw_output
        if target_format == "html":
            clean_output = sanitize_html_artifact(clean_output)
            if not clean_output.strip().startswith("<div") and not clean_output.strip().startswith("<table"):
                clean_output = f"<div class=\"lenny-artifact p-4 rounded-lg bg-gray-50 border border-gray-200\">\n{clean_output}\n</div>"

        sources = [
            {
                "document_id": c.document_id,
                "episode_title": c.episode_title,
                "guest": c.guest,
                "source_url": c.source_url,
                "relevance": round(c.similarity_score, 2),
            }
            for c in chunks
        ]

        return AgentResponse(
            route=RouteType.ARTIFACT,
            content=clean_output,
            sources=sources,
            grounded=True,
            model=self.llm.provider_name,
            artifact_type=target_format,  # 'html' or 'markdown'
            metadata={
                "target_format": target_format,
                "topic": search_topic,
                "retrieval_count": len(chunks),
                "retrieval_latency_ms": ret_latency_ms,
                "llm_latency_ms": llm_latency_ms,
            },
        )

