"""
Agent Orchestrator connecting AgentRouter with Skills (QA, Ship30, Artifact) and Provider Abstraction.
"""
import logging
from typing import Any, Dict, List, Optional

from backend.agent.router import AgentRouter
from backend.agent.skills import ArtifactSkill, QASkill, Ship30Skill
from backend.llm.provider import BaseLLMProvider, get_llm_provider
from backend.models.agent_models import AgentResponse, RouteDecision, RouteType
from backend.retrieval.qa import GroundedQAService
from backend.retrieval.retriever import Retriever

logger = logging.getLogger("backend.agent.orchestrator")


class AgentOrchestrator:
    """
    Main entry point for handling user requests.
    Routes queries to QA, Ship30, or Artifact skills using provider-agnostic abstractions.
    """

    def __init__(
        self,
        retriever: Optional[Retriever] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        router: Optional[AgentRouter] = None,
    ):
        self.retriever = retriever or Retriever()
        self.llm = llm_provider or get_llm_provider()
        self.router = router or AgentRouter()

        # Initialize skill handlers
        self.qa_service = GroundedQAService(retriever=self.retriever, llm=self.llm)
        self.qa_skill = QASkill(self.qa_service)
        self.ship30_skill = Ship30Skill(self.retriever, self.llm)
        self.artifact_skill = ArtifactSkill(self.retriever, self.llm)

    def process(
        self,
        user_query: str,
        forced_route: Optional[RouteType] = None,
        guest_filter: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> AgentResponse:
        """
        Processes a user request through classification and targeted skill execution.

        `history` is an optional list of prior messages [{role, content}] used to give the
        skills session context so follow-up questions can be answered accurately.
        """
        # Determine route
        if forced_route:
            decision = RouteDecision(
                route=forced_route,
                confidence=1.0,
                reason="Forced by caller parameter.",
                topic=user_query,
            )
        else:
            decision = self.router.classify(user_query)

        logger.info(f"Dispatching query to route '{decision.route.value}' (Confidence: {decision.confidence:.2f})")

        # Execute chosen skill
        if decision.route == RouteType.SHIP30:
            return self.ship30_skill.execute(query=user_query, topic=decision.topic, history=history)

        elif decision.route == RouteType.ARTIFACT:
            target_format = decision.target_format or "html"
            return self.artifact_skill.execute(
                query=user_query,
                target_format=target_format,
                topic=decision.topic,
                history=history,
            )

        else:  # RouteType.QA
            return self.qa_skill.execute(query=user_query, guest_filter=guest_filter, history=history)
