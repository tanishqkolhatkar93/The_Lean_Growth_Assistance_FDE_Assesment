"""
Pydantic/Dataclass schemas for request and response validation in the Lenny Growth Assistant API.
"""
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional
from backend.models.agent_models import RouteType


@dataclass
class CreateSessionRequest:
    title: Optional[str] = "New Growth Chat"
    user_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreateSessionRequest":
        return cls(
            title=data.get("title") or "New Growth Chat",
            user_id=data.get("user_id"),
        )


@dataclass
class SendMessageRequest:
    content: str
    provider: Optional[str] = "ollama"  # 'ollama' | 'gemini' | 'anthropic' | 'deterministic'
    skill_hint: Optional[str] = None    # 'qa' | 'ship30' | 'artifact'
    guest_filter: Optional[str] = None
    history: Optional[List[Dict[str, Any]]] = None  # prior messages: [{role, content}, ...]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SendMessageRequest":
        content = data.get("content", "").strip()
        if not content:
            raise ValueError("Message 'content' must not be empty.")
        return cls(
            content=content,
            provider=data.get("provider") or "ollama",
            skill_hint=data.get("skill_hint"),
            guest_filter=data.get("guest_filter"),
            history=data.get("history") if isinstance(data.get("history"), list) else None,
        )


@dataclass
class SessionResponse:
    id: str
    session_id: str
    title: str
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    message_count: int = 0
    preview_text: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SessionListResponse:
    sessions: List[Dict[str, Any]]
    total: int

    def to_dict(self) -> Dict[str, Any]:
        return {"sessions": self.sessions, "total": self.total}


@dataclass
class MessageResponse:
    id: str
    message_id: str
    session_id: str
    role: str
    content: str
    sources: List[Dict[str, Any]] = field(default_factory=list)
    route: str = "qa"
    model: Optional[str] = None
    artifact_type: Optional[str] = None
    grounded: bool = True
    latency_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MessageListResponse:
    session_id: str
    messages: List[Dict[str, Any]]
    total: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "messages": self.messages,
            "total": self.total,
        }


@dataclass
class ModelOptionResponse:
    provider: str
    model_name: str
    display_name: str
    type: str  # 'local' | 'cloud'
    status: str  # 'available' | 'unavailable'
    badge: str
    description: str
    status_message: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CreateArtifactRequest:
    session_id: str
    message_id: str
    type: str  # 'markdown' | 'html'
    content: str
    artifact_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreateArtifactRequest":
        session_id = data.get("session_id", "").strip()
        message_id = data.get("message_id", "").strip()
        art_type = data.get("type", "markdown").strip().lower()
        content = data.get("content", "").strip()
        if not session_id:
            raise ValueError("'session_id' is required.")
        if not message_id:
            raise ValueError("'message_id' is required.")
        if not content:
            raise ValueError("'content' is required.")
        if art_type not in ("markdown", "html"):
            raise ValueError("'type' must be 'markdown' or 'html'.")
        return cls(
            session_id=session_id,
            message_id=message_id,
            type=art_type,
            content=content,
            artifact_id=data.get("artifact_id"),
        )


@dataclass
class ArtifactResponse:
    id: str
    artifact_id: str
    session_id: str
    message_id: str
    type: str
    content: str
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ArtifactListResponse:
    artifacts: List[Dict[str, Any]]
    total: int

    def to_dict(self) -> Dict[str, Any]:
        return {"artifacts": self.artifacts, "total": self.total}

