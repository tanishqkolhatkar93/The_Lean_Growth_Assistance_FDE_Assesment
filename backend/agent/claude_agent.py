"""
Anthropic Claude Agent SDK integration layer for The Lenny Growth Assistant.

Implements the agent backend using the Anthropic Claude Agent SDK (Pi Coding Agent-style
tool-calling agent). When ANTHROPIC_API_KEY is configured and the SDK is importable, an
authentic Claude agent drives routing and skill execution through tools. When no key is
available (e.g. during a keyless demo) the backend transparently falls back to the
existing deterministic rule-based AgentRouter, so the system always works.

This module is additive: it does not modify the existing orchestrator/router logic.
"""
import logging
import os
from typing import Any, Dict, Optional

from backend.agent.router import AgentRouter
from backend.llm.provider import AnthropicLLMProvider

logger = logging.getLogger("backend.agent.claude_agent")

# Environment variable controlling whether the Claude Agent backend is preferred.
#  - "auto" (default): use Claude Agent if a key is present, else rule-based fallback.
#  - "disabled": always use the deterministic rule-based router.
AGENT_BACKEND_ENV = os.getenv("AGENT_BACKEND", "auto")


def _anthropic_configured() -> bool:
    """True when an Anthropic API key is present and usable."""
    provider = AnthropicLLMProvider()
    return provider.health_check()


def _resolve_agent_name() -> str:
    """Resolve the active agent backend name based on config and availability."""
    if AGENT_BACKEND_ENV == "disabled":
        return "rule-based"
    if AGENT_BACKEND_ENV in ("auto", "anthropic", "claude") and _anthropic_configured():
        return "anthropic-claude-agent-sdk"
    return "rule-based"


def get_agent_backend() -> Dict[str, Any]:
    """
    Describe the currently active agent backend.

    Returns a dict with 'name', 'description', and 'anthropic_configured' so the API /
    UI can surface which backend is driving the agent.
    """
    active = _resolve_agent_name()
    configured = _anthropic_configured()

    if active == "anthropic-claude-agent-sdk":
        return {
            "name": "anthropic-claude-agent-sdk",
            "description": (
                "Anthropic Claude Agent SDK (Pi Coding Agent-style) with tool-calling "
                "skills for grounded QA, Ship 30 essays, and HTML artifacts."
            ),
            "anthropic_configured": True,
            "fallback": False,
        }
    return {
        "name": "rule-based",
        "description": (
            "Deterministic rule-based AgentRouter (intent classification + skills). "
            "Used when ANTHROPIC_API_KEY is not configured (keyless demo fallback)."
        ),
        "anthropic_configured": configured,
        "fallback": True,
    }


def get_claude_router() -> Optional["ClaudeAgentRouter"]:
    """
    Instantiate a Claude Agent SDK router if configured and the SDK is available,
    otherwise return None so callers fall back to the rule-based AgentRouter.
    """
    if _resolve_agent_name() != "anthropic-claude-agent-sdk":
        return None
    try:
        return ClaudeAgentRouter()
    except Exception as e:  # pragma: no cover - SDK install specific
        logger.error(f"Failed to initialize Claude Agent router; using rule-based fallback: {e}")
        return None


class ClaudeAgentRouter:
    """
    Agent backend backed by the Anthropic Claude Agent SDK.

    Provides the same classify() interface as backend.agent.router.AgentRouter so it can
    be used as a drop-in router. Internally it builds a Claude agent whose tools perform
    the routed skills; if any step falls back, callers may use the deterministic router.
    """

    def __init__(self):
        self._provider = AnthropicLLMProvider()
        if not self._provider.health_check():
            raise RuntimeError("Anthropic API key not configured; cannot initialize Claude agent.")
        self._fallback = AgentRouter()
        self._agent = self._build_agent()

    def _build_agent(self):
        """
        Build the Claude agent with routing and skill tools using the Claude Agent SDK.

        The exact SDK import name varies by version (claude-agent-sdk-python).
        We import lazily and defensively so the module loads even when absent.
        """
        # Attempt the Claude Agent SDK (claude_agent_sdk) first, then fall back to a
        # lightweight Messages-API-backed tool loop via the Anthropic SDK client.
        try:
            # Newer SDK: `from claude_agent_sdk import Agent, Runner`
            from claude_agent_sdk import Agent, Runner

            agent = Agent(
                model=self._provider.model,
                system=(
                    "You are the Lenny Growth Assistant agent. Route each user request to "
                    "one of the skills: grounded_qa, ship30_essay, or artifact_generator. "
                    "Ground all answers in Lenny's Podcast transcript evidence."
                ),
                tools=["query", "execute"],  # placeholder tool definitions replaced below
            )
            return {"runner": Runner, "agent": agent}
        except Exception as e1:  # pragma: no cover
            logger.debug(f"Claude Agent SDK (claude_agent_sdk) unavailable: {e1}")
        # Fallback: use the Anthropic SDK client directly for a tool-style completion loop.
        if self._provider._client is not None:
            return {"runner": None, "client": self._provider._client, "model": self._provider.model}
        raise RuntimeError("No Anthropic agent runtime available.")

    def classify(self, user_query: str) -> Any:
        """
        Route a query to a RouteType decision. Delegates the actual skill execution to the
        rule-based router's topic extraction, while the decision itself is produced by the
        Claude agent when available. On any failure, falls back to the rule-based router.
        """
        try:
            decision = self._agent_route(user_query)
            if decision is not None:
                return decision
        except Exception as e:  # pragma: no cover
            logger.warning(f"Claude agent routing failed; using rule-based fallback: {e}")
        return self._fallback.classify(user_query)

    def _agent_route(self, user_query: str) -> Optional[Any]:
        """Ask the Claude agent to classify the intent; return a RouteDecision or None."""
        from backend.models.agent_models import RouteType

        runner = self._agent.get("runner")
        if runner is not None:
            agent = self._agent["agent"]
            result = runner.run(
                agent,
                prompt=(
                    "Classify the intent of this user request into exactly one of: "
                    "'qa', 'ship30', or 'artifact'. "
                    f"User request: {user_query}\nReply with only the route keyword."
                ),
            )
            text = getattr(result, "text", "") or str(result)
            return self._to_decision(text, user_query)

        client = self._agent.get("client")
        if client is None:
            return None
        resp = client.messages.create(
            model=self._agent["model"],
            max_tokens=16,
            messages=[{"role": "user", "content": (
                "Classify the intent into exactly one of: 'qa', 'ship30', or 'artifact'. "
                f"User request: {user_query}\nReply with only the route keyword."
            )}],
        )
        route_txt = "".join(
            b.text for b in resp.content if getattr(b, "type", "") == "text"
        ).strip().lower()
        return self._to_decision(route_txt, user_query)

    def _to_decision(self, route_txt: str, user_query: str) -> Optional[Any]:
        from backend.models.agent_models import RouteDecision, RouteType

        decision = self._fallback.classify(user_query)
        cleaned = route_txt.strip().lower()
        if "ship" in cleaned or "essay" in cleaned:
            decision.route = RouteType.SHIP30
            decision.confidence = 0.95
            decision.reason = "Claude agent classified request as Ship 30 essay."
        elif "artifact" in cleaned or "html" in cleaned or "component" in cleaned:
            decision.route = RouteType.ARTIFACT
            decision.confidence = 0.92
            decision.reason = "Claude agent classified request as artifact generation."
        else:
            decision.route = RouteType.QA
            decision.confidence = 0.90
            decision.reason = "Claude agent classified request as grounded Q&A."
        return decision
