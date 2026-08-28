"""
API Service Layer for Chat Sessions, Messages, and Grounded Agent Invocation.
"""
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from backend.agent.orchestrator import AgentOrchestrator
from backend.agent.router import AgentRouter
from backend.api.schemas import (
    CreateSessionRequest,
    MessageListResponse,
    MessageResponse,
    ModelOptionResponse,
    SendMessageRequest,
    SessionListResponse,
    SessionResponse,
)
from backend.db.connection import DatabaseConnection, get_db_connection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.llm.exceptions import (
    InvalidProviderError,
    MissingAPIKeyError,
    ModelTimeoutError,
    ProviderUnavailableError,
)
from backend.llm.provider import (
    AnthropicLLMProvider,
    GeminiLLMProvider,
    OllamaLLMProvider,
    get_llm_provider,
)
from backend.models.agent_models import RouteType
from backend.observability.structured_logger import StructuredEventLogger
from backend.retrieval.embedder import get_embedder
from backend.retrieval.retriever import Retriever

logger = logging.getLogger("backend.api.service")


class ChatAPIService:
    """
    Coordinates repository operations, model provider selection, and agent execution.
    """

    def __init__(self, db: Optional[DatabaseConnection] = None):
        self.db = db or get_db_connection()
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.embedder = get_embedder()
        self.retriever = Retriever(repository=self.repository, embedder=self.embedder)
        self.router = AgentRouter()

    def create_session(self, req: CreateSessionRequest) -> SessionResponse:
        """
        Creates a new conversation session.
        """
        session_id = f"session-{uuid.uuid4().hex[:12]}"
        title = (req.title or "New Growth Chat").strip()
        record = self.repository.create_session(
            session_id=session_id,
            title=title,
            user_id=req.user_id,
        )
        return SessionResponse(
            id=record.session_id,
            session_id=record.session_id,
            title=record.title,
            user_id=record.user_id,
            created_at=record.created_at,
            updated_at=record.updated_at,
            message_count=0,
            preview_text="",
        )

    def get_sessions(self, user_id: Optional[str] = None) -> SessionListResponse:
        """
        Retrieves all sessions ordered by most recently updated.
        """
        records = self.repository.get_sessions(user_id=user_id)
        sessions_list = [r.to_dict() for r in records]
        return SessionListResponse(sessions=sessions_list, total=len(sessions_list))

    def get_session(self, session_id: str) -> Optional[SessionResponse]:
        """
        Retrieves a single session by session_id.
        """
        record = self.repository.get_session(session_id)
        if not record:
            return None
        return SessionResponse(
            id=record.session_id,
            session_id=record.session_id,
            title=record.title,
            user_id=record.user_id,
            created_at=record.created_at,
            updated_at=record.updated_at,
            message_count=record.message_count,
            preview_text=record.preview_text,
        )

    def delete_session(self, session_id: str) -> bool:
        """
        Deletes a session and cascades deletion of its messages.
        """
        return self.repository.delete_session(session_id)

    def get_messages(self, session_id: str) -> MessageListResponse:
        """
        Retrieves all messages strictly belonging to session_id (strict session isolation).
        """
        records = self.repository.get_messages_by_session_id(session_id)
        msg_list = [r.to_dict() for r in records]
        return MessageListResponse(session_id=session_id, messages=msg_list, total=len(msg_list))

    def send_message(self, session_id: str, req: SendMessageRequest) -> MessageResponse:
        """
        Sends a user message in session_id, performs grounded retrieval, invokes the selected LLM provider,
        persists both user and assistant messages, and returns the assistant response.
        """
        # 1. Ensure session exists or create it
        session = self.repository.get_session(session_id)
        is_first_message = False
        if not session:
            title = req.content[:40] if len(req.content) <= 40 else f"{req.content[:38]}..."
            session = self.repository.create_session(session_id=session_id, title=title)
            is_first_message = True
        elif session.message_count == 0:
            is_first_message = True

        # 2. Persist User Message
        user_msg_id = f"msg-{uuid.uuid4().hex[:12]}-u"
        self.repository.create_message(
            message_id=user_msg_id,
            session_id=session_id,
            role="user",
            content=req.content,
        )

        # 3. Update session title if first message
        if is_first_message:
            new_title = req.content[:40] if len(req.content) <= 40 else f"{req.content[:38]}..."
            self.repository.update_session_title(session_id, new_title)

        # 4. Resolve LLM Provider
        provider_name = (req.provider or "ollama").lower().strip()
        try:
            llm_provider = get_llm_provider(
                provider_name=provider_name,
                fallback_to_offline=True,  # graceful fallback for offline/demo reliability
            )
        except Exception as e:
            logger.error(f"Error obtaining LLM provider '{provider_name}': {e}")
            llm_provider = get_llm_provider("deterministic")

        # 5. Initialize Orchestrator with provider
        orchestrator = AgentOrchestrator(
            retriever=self.retriever,
            llm_provider=llm_provider,
            router=self.router,
        )

        # 6. Execute routed agent task
        forced_route = None
        if req.skill_hint:
            try:
                forced_route = RouteType(req.skill_hint.lower())
            except ValueError:
                forced_route = None

        start_time = time.time()
        request_id = f"req-{uuid.uuid4().hex[:12]}"
        error_type: Optional[str] = None

        # Build multi-turn conversation history from prior persisted messages so
        # follow-up questions are answered with session context (4.1).
        history: List[Dict[str, str]] = []
        if req.history:
            history = [
                {"role": str(h.get("role", "user")), "content": str(h.get("content", ""))}
                for h in req.history
                if isinstance(h, dict) and h.get("content")
            ]
        else:
            # Fallback: derive history from the persisted messages in this session,
            # excluding the assistant response (not yet persisted) and the current
            # user message just stored.
            prior_records = self.repository.get_messages_by_session_id(session_id)
            for r in prior_records:
                if r.message_id == user_msg_id:
                    continue
                history.append({"role": r.role, "content": r.content})

        try:
            agent_res = orchestrator.process(
                user_query=req.content,
                forced_route=forced_route,
                guest_filter=req.guest_filter,
                history=history[-10:] if history else None,  # cap to recent context
            )
        except Exception as e:
            error_type = type(e).__name__
            total_lat = (time.time() - start_time) * 1000.0
            StructuredEventLogger.log_event(
                request_id=request_id,
                session_id=session_id,
                provider=provider_name,
                model=getattr(llm_provider, "provider_name", provider_name),
                retrieved_chunk_count=0,
                retrieval_latency_ms=0.0,
                llm_latency_ms=0.0,
                total_latency_ms=total_lat,
                artifact_type=None,
                error_type=error_type,
                status="error",
            )
            raise

        total_latency_ms = (time.time() - start_time) * 1000.0
        latency_ms = int(total_latency_ms)

        # Extract telemetry from metadata
        meta = agent_res.metadata or {}
        retrieved_chunk_cnt = meta.get("retrieval_count", len(agent_res.sources) if agent_res.sources else 0)
        ret_latency = meta.get("retrieval_latency_ms", 0.0)
        llm_lat = meta.get("llm_latency_ms", 0.0)

        # Structured observability logging
        StructuredEventLogger.log_event(
            request_id=request_id,
            session_id=session_id,
            provider=provider_name,
            model=agent_res.model,
            retrieved_chunk_count=retrieved_chunk_cnt,
            retrieval_latency_ms=ret_latency,
            llm_latency_ms=llm_lat,
            total_latency_ms=total_latency_ms,
            artifact_type=agent_res.artifact_type,
            error_type=None,
            status="success",
            route=agent_res.route.value if hasattr(agent_res.route, "value") else str(agent_res.route),
            grounded=agent_res.grounded,
        )

        # 7. Persist Assistant Message
        asst_msg_id = f"msg-{uuid.uuid4().hex[:12]}-a"
        assistant_record = self.repository.create_message(
            message_id=asst_msg_id,
            session_id=session_id,
            role="assistant",
            content=agent_res.content,
            sources=agent_res.sources,
            route=agent_res.route.value,
            model=agent_res.model,
            artifact_type=agent_res.artifact_type,
            grounded=agent_res.grounded,
            latency_ms=latency_ms,
            metadata=agent_res.metadata,
        )

        # 8. Auto-persist Artifact if generated
        if agent_res.artifact_type in ("markdown", "html", "ship30_atomic_essay", "html_component", "markdown_table") and agent_res.content:
            artifact_kind = "html" if (agent_res.artifact_type == "html" or "<div" in agent_res.content or "<table" in agent_res.content) else "markdown"
            artifact_id = f"art-{uuid.uuid4().hex[:12]}"
            self.repository.create_artifact(
                artifact_id=artifact_id,
                session_id=session_id,
                message_id=asst_msg_id,
                artifact_type=artifact_kind,
                content=agent_res.content,
            )

        return MessageResponse(
            id=assistant_record.message_id,
            message_id=assistant_record.message_id,
            session_id=assistant_record.session_id,
            role=assistant_record.role,
            content=assistant_record.content,
            sources=assistant_record.sources,
            route=assistant_record.route,
            model=assistant_record.model,
            artifact_type=assistant_record.artifact_type,
            grounded=assistant_record.grounded,
            latency_ms=assistant_record.latency_ms,
            metadata=assistant_record.metadata,
            created_at=assistant_record.created_at,
        )

    def create_artifact(self, req: "CreateArtifactRequest") -> "ArtifactResponse":
        """
        Creates and persists a new artifact.
        """
        from backend.api.schemas import ArtifactResponse
        artifact_id = req.artifact_id or f"art-{uuid.uuid4().hex[:12]}"
        record = self.repository.create_artifact(
            artifact_id=artifact_id,
            session_id=req.session_id,
            message_id=req.message_id,
            artifact_type=req.type,
            content=req.content,
        )
        return ArtifactResponse(
            id=record.artifact_id,
            artifact_id=record.artifact_id,
            session_id=record.session_id,
            message_id=record.message_id,
            type=record.type,
            content=record.content,
            created_at=record.created_at,
        )

    def get_artifact(self, artifact_id: str) -> Optional["ArtifactResponse"]:
        """
        Retrieves a single artifact by artifact_id.
        """
        from backend.api.schemas import ArtifactResponse
        record = self.repository.get_artifact(artifact_id)
        if not record:
            return None
        return ArtifactResponse(
            id=record.artifact_id,
            artifact_id=record.artifact_id,
            session_id=record.session_id,
            message_id=record.message_id,
            type=record.type,
            content=record.content,
            created_at=record.created_at,
        )

    def get_artifacts_by_session(self, session_id: str) -> "ArtifactListResponse":
        """
        Retrieves all artifacts for a given session.
        """
        from backend.api.schemas import ArtifactListResponse
        records = self.repository.get_artifacts_by_session_id(session_id)
        return ArtifactListResponse(
            artifacts=[r.to_dict() for r in records],
            total=len(records),
        )


    def get_models(self) -> List[Dict[str, Any]]:
        """
        Returns status and metadata for available model providers.
        """
        ollama_p = OllamaLLMProvider()
        ollama_ok = ollama_p.health_check()

        gemini_p = GeminiLLMProvider()
        gemini_ok = gemini_p.health_check()

        anthropic_p = AnthropicLLMProvider()
        anthropic_ok = anthropic_p.health_check()

        return [
            ModelOptionResponse(
                provider="ollama",
                model_name=ollama_p.model,
                display_name=f"Ollama ({ollama_p.model})",
                type="local",
                status="available" if ollama_ok else "unavailable",
                badge="Local Demo",
                description="Mandatory local inference via Ollama runtime at localhost:11434",
                status_message="Ollama is operational locally" if ollama_ok else "Ollama daemon unreachable at localhost:11434 (offline fallback active)",
            ).to_dict(),
            ModelOptionResponse(
                provider="gemini",
                model_name=gemini_p.model,
                display_name="Gemini 2.5 Flash",
                type="cloud",
                status="available" if gemini_ok else "unavailable",
                badge="Cloud Provider",
                description="Google GenAI Cloud inference with server-side API key protection",
                status_message="Cloud API key configured" if gemini_ok else "GEMINI_API_KEY is not set or is placeholder",
            ).to_dict(),
            ModelOptionResponse(
                provider="anthropic",
                model_name=anthropic_p.model,
                display_name="Anthropic Claude",
                type="cloud",
                status="available" if anthropic_ok else "unavailable",
                badge="Cloud Provider",
                description="Anthropic Claude Cloud inference via the Claude Agent SDK",
                status_message="ANTROPIC_API_KEY configured (Claude Agent backend active)" if anthropic_ok else "ANTHROPIC_API_KEY is not set or is placeholder",
            ).to_dict(),
        ]
