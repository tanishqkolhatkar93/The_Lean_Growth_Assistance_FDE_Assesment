"""
Security and HTML Sanitization Module for Lenny's Podcast Artifacts.
Implements Defense-in-Depth for untrusted model-generated content.
"""
from .sanitizer import (
    HTMLSanitizer,
    SecurityPolicyViolation,
    sanitize_html_artifact,
    build_secure_html_document,
    audit_html_security,
)

__all__ = [
    "HTMLSanitizer",
    "SecurityPolicyViolation",
    "sanitize_html_artifact",
    "build_secure_html_document",
    "audit_html_security",
]
