"""
Domain models for Agent Routing, Provider Configuration, and Skill Outputs.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class RouteType(str, Enum):
    QA = "qa"
    SHIP30 = "ship30"
    ARTIFACT = "artifact"


class ProviderType(str, Enum):
    OLLAMA = "ollama"
    GEMINI = "gemini"
    ANTHROPIC = "anthropic"
    DETERMINISTIC = "deterministic"


@dataclass
class RouteDecision:
    """
    Result of agent query classification and routing.
    """
    route: RouteType
    confidence: float
    reason: str
    target_format: Optional[str] = None  # e.g., 'markdown', 'html' for artifact route
    topic: Optional[str] = None


@dataclass
class AgentResponse:
    """
    Unified agent response object returned by routed skills.
    """
    route: RouteType
    content: str
    sources: List[Dict[str, Any]] = field(default_factory=list)
    grounded: bool = True
    model: str = "default"
    metadata: Dict[str, Any] = field(default_factory=dict)
    artifact_type: Optional[str] = None  # e.g. 'ship30_atomic_essay', 'html_component', 'markdown_table'

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "route": self.route.value,
            "content": self.content,
            "sources": self.sources,
            "grounded": self.grounded,
            "model": self.model,
            "metadata": self.metadata,
        }
        if self.artifact_type:
            res["artifact_type"] = self.artifact_type
        return res
