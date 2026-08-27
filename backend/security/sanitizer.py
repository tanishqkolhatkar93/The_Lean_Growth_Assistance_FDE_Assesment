"""
HTML Sanitizer and Security Policy Enforcement Engine.

Implements Defense-in-Depth for untrusted LLM-generated HTML/CSS artifacts:
1. Regex & Tag Sanitization (Stripping <script>, <object>, <embed>, <applet>, <base>, <form>, event handlers, javascript: URLs)
2. Parent frame protection (stripping target="_top" / target="_parent" and window.parent scripts)
3. Content Security Policy (CSP) embedding (<meta http-equiv="Content-Security-Policy">)
4. Isolated Sandboxed Document Wrapping.
"""

import html
import re
from typing import Any, Dict, List, Tuple


class SecurityPolicyViolation(Exception):
    """Raised when critical security invariants are violated."""
    pass


# Strict CSP for untrusted artifacts
ARTIFACT_CSP = (
    "default-src 'none'; "
    "style-src 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src data: https://fonts.gstatic.com; "
    "img-src data: https: http:; "
    "media-src data: https:; "
    "sandbox;"
)


class HTMLSanitizer:
    """
    Robust, multi-pass HTML sanitizer for untrusted model outputs.
    Removes executable scripts, event handlers, javascript URIs, and dangerous embedding tags.
    """

    # 1. Dangerous element tags to remove completely (including contents)
    DANGEROUS_TAGS_WITH_CONTENT = [
        r"<script\b[^>]*>[\s\S]*?<\/script\b[^>]*>",
        r"<style\b[^>]*>[\s\S]*?expression[\s\S]*?<\/style\b[^>]*>",
        r"<object\b[^>]*>[\s\S]*?<\/object\b[^>]*>",
        r"<embed\b[^>]*>[\s\S]*?<\/embed\b[^>]*>",
        r"<applet\b[^>]*>[\s\S]*?<\/applet\b[^>]*>",
    ]

    # 2. Dangerous standalone tags to remove
    DANGEROUS_STANDALONE_TAGS = [
        r"<\/?(?:script|object|embed|applet|base|link\s+(?:[^>]*\b(?:rel=[\"']?import|href=[\"']?javascript)[^>]*)|form|input|button(?:\s+[^>]*\btype=[\"']?submit)|meta(?:\s+[^>]*\bhttp-equiv=[\"']?refresh)|frame|frameset)\b[^>]*>",
    ]

    # 3. Event handler attributes (onclick, onerror, onload, onmouseover, onfocus, etc.)
    EVENT_HANDLER_PATTERN = re.compile(
        r"""\s+on[a-zA-Z0-9_\-]+(?:\s*=\s*(?:'[^']*'|"[^"]*"|[^\s>]+))?""",
        re.IGNORECASE,
    )

    # 4. Javascript/VBScript/Data URIs in attributes
    JAVASCRIPT_URI_PATTERN = re.compile(
        r"""(?:href|src|action|formaction|data|poster|background)\s*=\s*(?:["']?\s*(?:javascript|vbscript|data\s*:\s*text\/(?:html|javascript))\s*:[^"'>\s]*)""",
        re.IGNORECASE,
    )

    # 5. Parent frame navigation targeting
    PARENT_TARGET_PATTERN = re.compile(
        r"""target\s*=\s*["']?(?:_top|_parent|_self)["']?""",
        re.IGNORECASE,
    )

    # 6. Nested or unsafe iframe tags
    UNSAFE_IFRAME_PATTERN = re.compile(
        r"""<iframe\b([^>]*)>(?:[\s\S]*?<\/iframe>)?|(?:\/?>)""",
        re.IGNORECASE,
    )

    # 7. Obfuscated / Entity-encoded javascript: schemes
    ENTITY_JAVASCRIPT_PATTERN = re.compile(
        r"""(?:j\s*a\s*v\s*a\s*s\s*c\s*r\s*i\s*p\s*t|v\s*b\s*s\s*c\s*r\s*i\s*p\s*t)\s*:""",
        re.IGNORECASE,
    )

    @classmethod
    def sanitize(cls, raw_html: str) -> Tuple[str, List[str]]:
        """
        Sanitizes raw HTML content and returns the safe HTML alongside detected/removed security items.
        """
        if not raw_html or not isinstance(raw_html, str):
            return "", []

        cleaned = raw_html
        detections: List[str] = []

        # Pass 1: Decode HTML entities for URI inspection to catch obfuscated `jav&#x61;script:`
        # Normalize null bytes and control chars
        cleaned = cleaned.replace("\x00", "").replace("\r\n", "\n")

        # Pass 2: Remove dangerous block elements with content
        for pattern in cls.DANGEROUS_TAGS_WITH_CONTENT:
            if re.search(pattern, cleaned, re.IGNORECASE):
                detections.append("dangerous_tag_with_content")
                cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

        # Pass 3: Remove standalone dangerous tags
        for pattern in cls.DANGEROUS_STANDALONE_TAGS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                detections.append("dangerous_standalone_tag")
                cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

        # Pass 4: Strip all `on*` event handlers
        if cls.EVENT_HANDLER_PATTERN.search(cleaned):
            detections.append("event_handler_attribute")
            cleaned = cls.EVENT_HANDLER_PATTERN.sub("", cleaned)

        # Pass 5: Strip javascript:, vbscript:, and data:text/html / data:text/javascript URIs
        cleaned = re.sub(
            r"""(?:\bhref|\bsrc|\baction|\bformaction|\bdata|\bposter|\bbackground)\s*=\s*(?:'[^']*?(?:javascript|vbscript|data\s*:\s*text\/(?:html|javascript))[^']*?'|"[^"]*?(?:javascript|vbscript|data\s*:\s*text\/(?:html|javascript))[^"]*?"|[^\s>]*?(?:javascript|vbscript|data\s*:\s*text\/(?:html|javascript))[^\s>]*)""",
            'href="#"',
            cleaned,
            flags=re.IGNORECASE,
        )

        # Catch obfuscated javascript links inside attributes
        def clean_attributes(match: re.Match) -> str:
            tag_text = match.group(0)
            # Decode entities inside attribute values to inspect
            decoded = html.unescape(tag_text)
            if cls.ENTITY_JAVASCRIPT_PATTERN.search(decoded) or "data:text/html" in decoded.lower():
                detections.append("obfuscated_javascript_uri")
                tag_text = re.sub(r"""\b(?:href|src|action)\s*=\s*(?:'[^']*'|"[^"]*"|[^\s>]+)""", 'href="#"', tag_text, flags=re.IGNORECASE)
            return tag_text

        cleaned = re.sub(r"<[a-zA-Z0-9\-]+(\s+[^>]*)?>", clean_attributes, cleaned)

        # Pass 6: Neutralize parent-frame navigation targeting
        if cls.PARENT_TARGET_PATTERN.search(cleaned):
            detections.append("parent_target_navigation")
            cleaned = cls.PARENT_TARGET_PATTERN.sub('target="_blank" rel="noopener noreferrer"', cleaned)

        # Pass 7: Sanitize or strip nested iframes
        def sanitize_iframe(match: re.Match) -> str:
            detections.append("nested_iframe_sanitized")
            attrs = match.group(1) or ""
            # Strip out any javascript src or srcdoc
            attrs = re.sub(r"""\b(?:src|srcdoc)\s*=\s*(?:'[^']*'|"[^"]*"|[^\s>]+)""", "", attrs, flags=re.IGNORECASE)
            # Enforce empty sandbox attribute
            return f'<div class="embedded-iframe-placeholder" data-note="nested-frame-neutralized"></div>'

        cleaned = re.sub(r"<iframe\b([^>]*)>(?:[\s\S]*?<\/iframe>)?", sanitize_iframe, cleaned, flags=re.IGNORECASE)

        # Pass 8: Strip CSS expressions inside style attributes
        cleaned = re.sub(r"""style\s*=\s*(['"])[^'"]*(?:expression|behavior|-moz-binding)[^'"]*\1""", "", cleaned, flags=re.IGNORECASE)

        return cleaned.strip(), detections


def sanitize_html_artifact(html_content: str) -> str:
    """Convenience helper to sanitize an HTML artifact string."""
    safe_html, _ = HTMLSanitizer.sanitize(html_content)
    return safe_html


def audit_html_security(html_content: str) -> Dict[str, Any]:
    """Audits raw HTML content for security policy compliance."""
    safe_html, detections = HTMLSanitizer.sanitize(html_content)
    return {
        "is_safe": len(detections) == 0,
        "detections": detections,
        "sanitized_length": len(safe_html),
        "csp_enforced": True,
    }


def build_secure_html_document(
    html_body: str,
    title: str = "Lenny Growth Artifact",
    enable_dark_theme: bool = True,
) -> str:
    """
    Wraps sanitized HTML content in a complete, self-contained, sandboxed HTML5 document
    embedded with strict Content Security Policy (CSP) and safe CSS styling.
    """
    sanitized_body, _ = HTMLSanitizer.sanitize(html_body)

    theme_bg = "#030712" if enable_dark_theme else "#ffffff"
    theme_text = "#f3f4f6" if enable_dark_theme else "#111827"
    card_bg = "#111827" if enable_dark_theme else "#f9fafb"
    border_color = "#1f2937" if enable_dark_theme else "#e5e7eb"
    accent_color = "#f59e0b"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Security-Policy" content="{ARTIFACT_CSP}">
  <meta name="referrer" content="no-referrer">
  <title>{html.escape(title)}</title>
  <style>
    *, *::before, *::after {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}
    html, body {{
      width: 100%;
      min-height: 100%;
      background-color: {theme_bg};
      color: {theme_text};
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      line-height: 1.6;
      font-size: 14px;
      -webkit-font-smoothing: antialiased;
    }}
    body {{
      padding: 24px 20px;
    }}
    .lenny-artifact {{
      max-width: 100%;
      margin: 0 auto;
    }}
    h1, h2, h3, h4, h5, h6 {{
      color: #ffffff;
      margin-top: 1.25em;
      margin-bottom: 0.5em;
      font-weight: 700;
      line-height: 1.3;
    }}
    h1 {{ font-size: 1.5rem; }}
    h2 {{ font-size: 1.25rem; }}
    h3 {{ font-size: 1.1rem; }}
    p {{
      margin-bottom: 1em;
      color: #d1d5db;
    }}
    a {{
      color: {accent_color};
      text-decoration: underline;
      text-underline-offset: 2px;
    }}
    ul, ol {{
      margin-left: 1.5em;
      margin-bottom: 1em;
      color: #d1d5db;
    }}
    li {{
      margin-bottom: 0.35em;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 1.5em 0;
      border: 1px solid {border_color};
      border-radius: 8px;
      overflow: hidden;
    }}
    th, td {{
      padding: 10px 14px;
      text-align: left;
      border-bottom: 1px solid {border_color};
    }}
    th {{
      background-color: #0f172a;
      color: #f8fafc;
      font-weight: 600;
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    tr:nth-child(even) {{
      background-color: {card_bg};
    }}
    .card, .artifact-card {{
      background-color: {card_bg};
      border: 1px solid {border_color};
      border-radius: 12px;
      padding: 18px;
      margin-bottom: 16px;
    }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 9999px;
      font-size: 11px;
      font-weight: 600;
      background: rgba(245, 158, 11, 0.15);
      color: {accent_color};
      border: 1px solid rgba(245, 158, 11, 0.3);
    }}
    pre, code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
    }}
    code {{
      background-color: #0f172a;
      padding: 2px 5px;
      border-radius: 4px;
      color: #fbbf24;
    }}
    pre {{
      background-color: #020617;
      border: 1px solid {border_color};
      border-radius: 8px;
      padding: 14px;
      overflow-x: auto;
      margin-bottom: 1em;
    }}
  </style>
</head>
<body>
  <div class="lenny-artifact">
    {sanitized_body}
  </div>
</body>
</html>"""
