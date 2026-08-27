"""
Production-Grade Structured Observability and Metrics Logger for Lenny Growth Assistant.

Exposes key performance indicators (KPIs) and operational metadata:
- request_id: Unique correlation identifier
- session_id: Conversation session identifier
- provider: LLM provider (ollama, gemini, deterministic)
- model: Underlying model name (e.g., llama3.2, gemini-2.5-flash)
- retrieved_chunk_count: Number of chunks passing relevance threshold
- retrieval_latency_ms: Vector similarity retrieval duration
- llm_latency_ms: LLM generation duration
- total_latency_ms: End-to-end request processing duration
- artifact_type: Type of artifact generated (html, markdown, none)
- error_type: Categorized error classification (if applicable)

Strict Security Rule:
- Automatically sanitizes and scrubs API keys, auth tokens, passwords, and sensitive credentials.
"""
import datetime
import json
import logging
import re
import sys
from typing import Any, Dict, List, Optional

logger = logging.getLogger("backend.observability")


# Regex patterns for identifying and scrubbing secrets
SECRET_PATTERNS = [
    (re.compile(r'(AIza[0-9A-Za-z-_]{35})'), '[REDACTED_GEMINI_KEY]'),
    (re.compile(r'(Bearer\s+)[a-zA-Z0-9_\-\.]+'), r'\1[REDACTED_TOKEN]'),
    (re.compile(r'(key=)[a-zA-Z0-9_\-]+', re.IGNORECASE), r'\1[REDACTED]'),
    (re.compile(r'(api[_-]?key\s*[:=]\s*["\']?)[a-zA-Z0-9_\-]+(["\']?)', re.IGNORECASE), r'\1[REDACTED_API_KEY]\2'),
    (re.compile(r'(password\s*[:=]\s*["\']?)[^"\'\s]+(["\']?)', re.IGNORECASE), r'\1[REDACTED_PASSWORD]\2'),
    (re.compile(r'(token\s*[:=]\s*["\']?)[a-zA-Z0-9_\-\.]+(["\']?)', re.IGNORECASE), r'\1[REDACTED_TOKEN]\2'),
    (re.compile(r'(postgres(?:ql)?:\/\/[^:]+:)[^@]+(@)', re.IGNORECASE), r'\1[REDACTED_DB_PASSWORD]\2'),
]


def sanitize_sensitive_data(obj: Any) -> Any:
    """
    Recursively scrubs secrets and sensitive credential patterns from strings, dicts, and lists.
    """
    if isinstance(obj, str):
        cleaned = obj
        for pattern, replacement in SECRET_PATTERNS:
            cleaned = pattern.sub(replacement, cleaned)
        return cleaned
    elif isinstance(obj, dict):
        sanitized_dict = {}
        for k, v in obj.items():
            # Redact known secret key names completely
            if any(secret_word in k.lower() for secret_word in ("api_key", "secret", "password", "token", "auth_header")):
                sanitized_dict[k] = "[REDACTED]"
            else:
                sanitized_dict[k] = sanitize_sensitive_data(v)
        return sanitized_dict
    elif isinstance(obj, (list, tuple)):
        return [sanitize_sensitive_data(item) for item in obj]
    return obj


class StructuredEventLogger:
    """
    Emits structured JSON logs for auditability, tracing, and metric collection.
    """

    _event_history: List[Dict[str, Any]] = []

    @classmethod
    def log_event(
        cls,
        request_id: str,
        session_id: Optional[str],
        provider: str,
        model: str,
        retrieved_chunk_count: int = 0,
        retrieval_latency_ms: float = 0.0,
        llm_latency_ms: float = 0.0,
        total_latency_ms: float = 0.0,
        artifact_type: Optional[str] = None,
        error_type: Optional[str] = None,
        status: str = "success",
        route: Optional[str] = None,
        grounded: Optional[bool] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Constructs, sanitizes, records, and outputs a structured log event.
        """
        event = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "request_id": request_id,
            "session_id": session_id or "unassigned",
            "provider": provider,
            "model": model,
            "retrieved_chunk_count": int(retrieved_chunk_count),
            "retrieval_latency_ms": round(float(retrieval_latency_ms), 2),
            "llm_latency_ms": round(float(llm_latency_ms), 2),
            "total_latency_ms": round(float(total_latency_ms), 2),
            "artifact_type": artifact_type or "none",
            "error_type": error_type,
            "status": status,
            "route": route,
            "grounded": grounded,
        }

        if extra:
            event["extra"] = extra

        # Sanitize sensitive fields before printing or storing
        sanitized_event = sanitize_sensitive_data(event)

        # Output JSON structured log to stderr so stdin/stdout pipelines remain clean
        sys.stderr.write(f"[STRUCTURED_LOG] {json.dumps(sanitized_event)}\n")
        sys.stderr.flush()

        # Store in memory history for observability test inspection
        cls._event_history.append(sanitized_event)
        if len(cls._event_history) > 100:
            cls._event_history.pop(0)

        return sanitized_event

    @classmethod
    def get_recent_events(cls) -> List[Dict[str, Any]]:
        return list(cls._event_history)

    @classmethod
    def clear_history(cls):
        cls._event_history.clear()
