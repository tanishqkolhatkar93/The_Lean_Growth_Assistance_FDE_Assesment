"""
Request Router and Dispatcher for Lenny Growth Assistant API.
"""
import json
import logging
import re
from typing import Any, Dict, Optional, Tuple

from backend.api.schemas import CreateArtifactRequest, CreateSessionRequest, SendMessageRequest
from backend.api.service import ChatAPIService

logger = logging.getLogger("backend.api.router")


class APIRouter:
    def __init__(self, service: Optional[ChatAPIService] = None):
        self.service = service or ChatAPIService()

    def dispatch(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        query: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        """
        Dispatches incoming REST API requests to appropriate service methods.
        Returns (status_code, json_payload).
        """
        method = method.upper().strip()
        path = path.strip()
        body = body or {}
        query = query or {}

        # Normalize path
        if path.endswith("/") and len(path) > 1:
            path = path[:-1]

        try:
            # 1. Health Endpoint (Liveness)
            if method == "GET" and (path == "/api/health" or path == "/health"):
                return 200, {
                    "status": "healthy",
                    "service": "Lenny Growth Assistant API",
                    "database": "postgres" if self.service.db.is_postgres else "sqlite",
                }

            # 1b. Readiness Endpoint
            if method == "GET" and (path == "/api/health/ready" or path == "/health/ready"):
                ready_status = "ready"
                checks = {}

                # Database & chunks check
                try:
                    chunks_cnt = self.service.repository.count_chunks()
                    checks["database"] = {
                        "status": "ok",
                        "type": "postgres" if self.service.db.is_postgres else "sqlite",
                        "indexed_chunks": chunks_cnt,
                    }
                except Exception as e:
                    ready_status = "degraded"
                    checks["database"] = {
                        "status": "error",
                        "type": "postgres" if self.service.db.is_postgres else "sqlite",
                        "error": str(e),
                    }

                # Vector capability check
                try:
                    embedder = self.service.retriever.embedder
                    checks["vector"] = {
                        "status": "ok",
                        "provider": getattr(embedder, "provider_name", "standard"),
                        "vector_search_ready": True,
                    }
                except Exception as e:
                    ready_status = "degraded"
                    checks["vector"] = {"status": "error", "error": str(e)}

                # Model providers check
                try:
                    models = self.service.get_models()
                    checks["models"] = {
                        "status": "ok",
                        "available_count": len(models),
                        "providers": [m.get("provider") for m in models],
                    }
                except Exception as e:
                    ready_status = "degraded"
                    checks["models"] = {"status": "error", "error": str(e)}

                status_code = 200 if ready_status == "ready" else 503
                return status_code, {
                    "status": ready_status,
                    "service": "Lenny Growth Assistant API",
                    "checks": checks,
                }

            # 2. Model Options
            if method == "GET" and path == "/api/models":
                models = self.service.get_models()
                return 200, {"models": models}

            # 3. Sessions Collection: GET /api/sessions & POST /api/sessions
            if path == "/api/sessions":
                if method == "GET":
                    user_id = query.get("user_id")
                    result = self.service.get_sessions(user_id=user_id)
                    return 200, result.to_dict()
                elif method == "POST":
                    req = CreateSessionRequest.from_dict(body)
                    session = self.service.create_session(req)
                    return 201, session.to_dict()
                else:
                    return 405, {"error": "Method Not Allowed", "allowed": ["GET", "POST"]}

            # 4. Session Artifacts: GET /api/sessions/{session_id}/artifacts
            match_session_artifacts = re.match(r"^/api/sessions/([^/]+)/artifacts$", path)
            if match_session_artifacts:
                session_id = match_session_artifacts.group(1)
                if method == "GET":
                    result = self.service.get_artifacts_by_session(session_id)
                    return 200, result.to_dict()
                else:
                    return 405, {"error": "Method Not Allowed", "allowed": ["GET"]}

            # 5. Session Messages: GET /api/sessions/{session_id}/messages & POST /api/sessions/{session_id}/messages
            match_messages = re.match(r"^/api/sessions/([^/]+)/messages$", path)
            if match_messages:
                session_id = match_messages.group(1)
                if method == "GET":
                    result = self.service.get_messages(session_id)
                    return 200, result.to_dict()
                elif method == "POST":
                    try:
                        req = SendMessageRequest.from_dict(body)
                    except ValueError as e:
                        return 400, {"error": "Bad Request", "message": str(e)}

                    asst_msg = self.service.send_message(session_id, req)
                    return 200, asst_msg.to_dict()
                else:
                    return 405, {"error": "Method Not Allowed", "allowed": ["GET", "POST"]}

            # 6. Artifacts Collection: POST /api/artifacts
            if path == "/api/artifacts":
                if method == "POST":
                    try:
                        req = CreateArtifactRequest.from_dict(body)
                    except ValueError as e:
                        return 400, {"error": "Bad Request", "message": str(e)}
                    artifact = self.service.create_artifact(req)
                    return 201, artifact.to_dict()
                else:
                    return 405, {"error": "Method Not Allowed", "allowed": ["POST"]}

            # 7. Single Artifact: GET /api/artifacts/{artifact_id}
            match_artifact = re.match(r"^/api/artifacts/([^/]+)$", path)
            if match_artifact:
                artifact_id = match_artifact.group(1)
                if method == "GET":
                    artifact = self.service.get_artifact(artifact_id)
                    if not artifact:
                        return 404, {"error": "Not Found", "message": f"Artifact '{artifact_id}' not found"}
                    return 200, artifact.to_dict()
                else:
                    return 405, {"error": "Method Not Allowed", "allowed": ["GET"]}

            # 8. Single Session: GET /api/sessions/{session_id} & DELETE /api/sessions/{session_id}
            match_session = re.match(r"^/api/sessions/([^/]+)$", path)
            if match_session:
                session_id = match_session.group(1)
                if method == "GET":
                    session = self.service.get_session(session_id)
                    if not session:
                        return 404, {"error": "Not Found", "message": f"Session '{session_id}' not found"}
                    return 200, session.to_dict()
                elif method == "DELETE":
                    deleted = self.service.delete_session(session_id)
                    return 200, {"success": True, "session_id": session_id}
                else:
                    return 405, {"error": "Method Not Allowed", "allowed": ["GET", "DELETE"]}

            return 404, {"error": "Not Found", "message": f"Path '{path}' not recognized"}


        except Exception as e:
            logger.exception(f"Unhandled API error processing {method} {path}: {e}")
            return 500, {"error": "Internal Server Error", "message": str(e)}
