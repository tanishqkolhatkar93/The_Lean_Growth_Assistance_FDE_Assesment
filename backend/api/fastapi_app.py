"""
FastAPI application entry point for The Lenny Growth Assistant.

Exposes the same API surface as the JSON-stdio dispatcher (backend.api.router.APIRouter)
but as a proper ASGI/FastAPI application, providing auto-generated OpenAPI docs at
/docs and /openapi.json. All request handling is delegated to the existing
APIRouter.dispatch() so behaviour is identical to the CLI mode.
"""
import logging
import os
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from backend.api.router import APIRouter
from backend.api.schemas import (
    CreateArtifactRequest,
    CreateSessionRequest,
    SendMessageRequest,
)
from backend.agent.claude_agent import get_agent_backend

logger = logging.getLogger("backend.api.fastapi_app")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Lenny Growth Assistant API",
        description=(
            "Grounded retrieval, Ship 30 for 30 essay generation, and HTML artifact "
            "generation over Lenny's Podcast transcripts. Served via FastAPI with an "
            "Anthropic Claude Agent SDK backend and a deterministic rule-based fallback."
        ),
        version="1.0.0",
    )

    router = APIRouter()

    @app.get("/api/health")
    @app.get("/health")
    def health() -> Dict[str, Any]:
        status, body = router.dispatch("GET", "/api/health")
        return _respond(status, body)

    @app.get("/api/health/ready")
    @app.get("/health/ready")
    def readiness() -> Dict[str, Any]:
        status, body = router.dispatch("GET", "/api/health/ready")
        return _respond(status, body)

    @app.get("/api/models")
    def models() -> Dict[str, Any]:
        status, body = router.dispatch("GET", "/api/models")
        return _respond(status, body)

    @app.get("/api/sessions")
    def list_sessions(
        user_id: Optional[str] = Query(default=None),
    ) -> Dict[str, Any]:
        status, body = router.dispatch("GET", "/api/sessions", query={"user_id": user_id})
        return _respond(status, body)

    @app.post("/api/sessions", status_code=201)
    def create_session(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            req = CreateSessionRequest.from_dict(payload)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        status, body = router.dispatch("POST", "/api/sessions", body=payload)
        return _respond(status, body)

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str) -> Dict[str, Any]:
        status, body = router.dispatch("GET", f"/api/sessions/{session_id}")
        return _respond(status, body)

    @app.delete("/api/sessions/{session_id}")
    def delete_session(session_id: str) -> Dict[str, Any]:
        status, body = router.dispatch("DELETE", f"/api/sessions/{session_id}")
        return _respond(status, body)

    @app.get("/api/sessions/{session_id}/messages")
    def get_messages(session_id: str) -> Dict[str, Any]:
        status, body = router.dispatch("GET", f"/api/sessions/{session_id}/messages")
        return _respond(status, body)

    @app.post("/api/sessions/{session_id}/messages")
    def send_message(session_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            req = SendMessageRequest.from_dict(payload)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        status, body = router.dispatch(
            "POST",
            f"/api/sessions/{session_id}/messages",
            body=payload,
        )
        return _respond(status, body)

    @app.get("/api/sessions/{session_id}/artifacts")
    def get_session_artifacts(session_id: str) -> Dict[str, Any]:
        status, body = router.dispatch("GET", f"/api/sessions/{session_id}/artifacts")
        return _respond(status, body)

    @app.post("/api/artifacts", status_code=201)
    def create_artifact(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            req = CreateArtifactRequest.from_dict(payload)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        status, body = router.dispatch("POST", "/api/artifacts", body=payload)
        return _respond(status, body)

    @app.get("/api/artifacts/{artifact_id}")
    def get_artifact(artifact_id: str) -> Dict[str, Any]:
        status, body = router.dispatch("GET", f"/api/artifacts/{artifact_id}")
        return _respond(status, body)

    @app.get("/api/agent/backend")
    def agent_backend_info() -> Dict[str, Any]:
        backend = get_agent_backend()
        return {
            "backend": backend["name"],
            "description": backend["description"],
            "anthropic_configured": backend.get("anthropic_configured", False),
        }

    return app


def _respond(status: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a (status, body) dispatch result into a FastAPI response, raising for errors."""
    if status >= 400:
        raise HTTPException(status_code=status, detail=body)
    # FastAPI auto-serializes dictionaries; normalize non-JSON-serializable values
    return body


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
