"""
Deterministic, rule-based Agent Intent Classifier and Router.
Dispatches user requests to Q&A, Ship30, or Artifact skills with transparent confidence and rationale.
"""
import logging
import re
from typing import Optional, Tuple
from backend.models.agent_models import RouteDecision, RouteType

logger = logging.getLogger("backend.agent.router")

# Regex pattern triggers for Ship 30 for 30 essay generation
SHIP30_PATTERNS = [
    r"\bship\s*30\b",
    r"\bship30\b",
    r"\batomic\s*essay\b",
    r"\bwrite\s+(?:an?\s+)?(?:short\s+)?essay\b",
    r"\b250[\s-]word\s+essay\b",
    r"\bturn\s+this\s+into\s+an\s+essay\b",
    r"\bconvert\s+to\s+(?:an?\s+)?essay\b",
]

# Regex pattern triggers for HTML/Markdown artifact generation
ARTIFACT_PATTERNS = [
    r"\bgenerate\s+(?:an?\s+)?(?:html|css|component|card|table|widget|artifact|ui)\b",
    r"\bcreate\s+(?:an?\s+)?(?:html|css|interactive|card|table|ui|artifact)\b",
    r"\brender\s+(?:an?\s+)?(?:html|component|card|table|artifact|ui)\b",
    r"\bbuild\s+(?:an?\s+)?(?:html|card|table|ui|dashboard|widget)\b",
    r"\bexport\s+(?:as\s+)?(?:html|markdown\s+table|json)\b",
    r"\bhtml\s+(?:snippet|code|component|markup)\b",
    r"\bformat\s+as\s+(?:html|table|cards)\b",
]


class AgentRouter:
    """
    Classifies user intent into one of three explicit routes:
    - RouteType.QA: Standard grounded Q&A with episode citations
    - RouteType.SHIP30: Atomic essay formatted according to Ship 30 for 30 principles
    - RouteType.ARTIFACT: Renderable HTML component, table, or structured UI artifact
    """

    def classify(self, user_query: str) -> RouteDecision:
        """
        Determines the appropriate agent skill route for a given user query.
        """
        if not user_query or not user_query.strip():
            return RouteDecision(
                route=RouteType.QA,
                confidence=1.0,
                reason="Defaulting empty query to QA route.",
            )

        query_clean = user_query.strip()
        query_lower = query_clean.lower()

        # 1. Check for Ship30 intent
        for pattern in SHIP30_PATTERNS:
            if re.search(pattern, query_lower):
                logger.info(f"Routed query to SHIP30 via pattern '{pattern}'")
                return RouteDecision(
                    route=RouteType.SHIP30,
                    confidence=0.95,
                    reason=f"Matched Ship 30 for 30 essay trigger pattern: '{pattern}'",
                    topic=self._extract_topic(query_clean, pattern),
                )

        # 2. Check for Artifact intent (HTML / Markdown Card / Table)
        for pattern in ARTIFACT_PATTERNS:
            if re.search(pattern, query_lower):
                target_format = "html" if "html" in query_lower or "component" in query_lower or "ui" in query_lower else "markdown"
                logger.info(f"Routed query to ARTIFACT ({target_format}) via pattern '{pattern}'")
                return RouteDecision(
                    route=RouteType.ARTIFACT,
                    confidence=0.92,
                    reason=f"Matched artifact generation pattern: '{pattern}'",
                    target_format=target_format,
                    topic=self._extract_topic(query_clean, pattern),
                )

        # 3. Default to Grounded Q&A
        logger.info("Routed query to QA (default grounded retrieval)")
        return RouteDecision(
            route=RouteType.QA,
            confidence=0.90,
            reason="Standard product or growth question. Dispatched to Grounded QA.",
            topic=query_clean,
        )

    def _extract_topic(self, query: str, matched_pattern: str) -> str:
        """Helper to extract the substantive topic after stripping command phrases."""
        cleaned = re.sub(matched_pattern, "", query, flags=re.IGNORECASE)
        cleaned = re.sub(r"^(?:please|can you|help me|about|on|for)\s+", "", cleaned.strip(), flags=re.IGNORECASE)
        return cleaned.strip() or query
