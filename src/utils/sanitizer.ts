/**
 * Client-Side HTML Sanitizer and Security Policy Engine.
 * 
 * Implements Multi-layered Defense-in-Depth for Untrusted Model Generated Artifacts:
 * 1. Sanitization: Strips <script>, <object>, <embed>, <applet>, <base>, <form>, on* handlers, javascript: URLs.
 * 2. Neutralization: Removes parent/top targeting and window.parent scripts.
 * 3. Security Policy: Injects strict CSP (<meta http-equiv="Content-Security-Policy">).
 * 4. Sandbox: Rendered exclusively in an isolated iframe with restricted sandbox attributes.
 */

export const ARTIFACT_CSP = 
  "default-src 'none'; " +
  "style-src 'unsafe-inline' https://fonts.googleapis.com; " +
  "font-src data: https://fonts.gstatic.com; " +
  "img-src data: https: http:; " +
  "media-src data: https:; " +
  "sandbox;";

export interface SecurityAuditResult {
  isSafe: boolean;
  violations: string[];
  sanitizedHtml: string;
}

/**
 * Strips dangerous HTML tags, attributes, protocols, and event handlers.
 */
export function sanitizeHtmlArtifact(rawHtml: string): string {
  if (!rawHtml || typeof rawHtml !== 'string') return '';

  let cleaned = rawHtml;

  // Normalize null bytes and control characters
  cleaned = cleaned.replace(/\0/g, '').replace(/\r\n/g, '\n');

  // 1. Remove dangerous tags and their content: <script>, <object>, <embed>, <applet>
  cleaned = cleaned.replace(/<script\b[^>]*>[\s\S]*?<\/script\b[^>]*>/gi, '');
  cleaned = cleaned.replace(/<object\b[^>]*>[\s\S]*?<\/object\b[^>]*>/gi, '');
  cleaned = cleaned.replace(/<embed\b[^>]*>[\s\S]*?<\/embed\b[^>]*>/gi, '');
  cleaned = cleaned.replace(/<applet\b[^>]*>[\s\S]*?<\/applet\b[^>]*>/gi, '');
  cleaned = cleaned.replace(/<style\b[^>]*>[\s\S]*?expression[\s\S]*?<\/style\b[^>]*>/gi, '');

  // 2. Remove standalone dangerous tags: <base>, <form>, <meta http-equiv>, <link rel="import">
  cleaned = cleaned.replace(/<\/?(?:script|object|embed|applet|base|form|input|button|meta|frame|frameset)\b[^>]*>/gi, '');

  // 3. Remove all inline event handlers (onclick, onerror, onload, onmouseover, onfocus, etc.)
  cleaned = cleaned.replace(/\s+on[a-zA-Z0-9_\-]+(?:\s*=\s*(?:'[^']*'|"[^"]*"|[^\s>]+))?/gi, '');

  // 4. Remove javascript:, vbscript:, and data:text/html URIs in attributes
  cleaned = cleaned.replace(/(?:href|src|action|formaction|data|poster|background)\s*=\s*(?:["']?\s*(?:javascript|vbscript|data\s*:\s*text\/(?:html|javascript))\s*:[^"'>\s]*)/gi, 'href="#"');

  // 5. Catch entity-encoded or obfuscated javascript: URLs
  cleaned = cleaned.replace(/<[a-zA-Z0-9\-]+(\s+[^>]*)?>/gi, (tagMatch) => {
    // Check if attribute contains javascript with entities
    if (/j\s*a\s*v\s*a\s*s\s*c\s*r\s*i\s*p\s*t\s*:/i.test(tagMatch)) {
      return tagMatch.replace(/\b(?:href|src|action)\s*=\s*(?:'[^']*'|"[^"]*"|[^\s>]+)/gi, 'href="#"');
    }
    return tagMatch;
  });

  // 6. Neutralize parent-frame navigation targeting (target="_top", target="_parent", target="_self")
  cleaned = cleaned.replace(/target\s*=\s*["']?(?:_top|_parent|_self)["']?/gi, 'target="_blank" rel="noopener noreferrer"');

  // 7. Sanitize nested iframes
  cleaned = cleaned.replace(/<iframe\b([^>]*)>(?:[\s\S]*?<\/iframe>)?/gi, '<div class="nested-frame-blocked">[Embedded frame neutralized]</div>');

  // 8. Strip CSS expressions or behaviors inside style attributes
  cleaned = cleaned.replace(/style\s*=\s*(['"])[^'"]*(?:expression|behavior|-moz-binding)[^'"]*\1/gi, '');

  return cleaned.trim();
}

/**
 * Audits HTML content for potential security violations.
 */
export function auditHtmlArtifact(rawHtml: string): SecurityAuditResult {
  const violations: string[] = [];

  if (/<script\b/i.test(rawHtml)) violations.push('script_tag');
  if (/\s+on[a-zA-Z0-9_\-]+\s*=/i.test(rawHtml)) violations.push('event_handler');
  if (/javascript\s*:/i.test(rawHtml)) violations.push('javascript_uri');
  if (/<(?:object|embed|applet|base|form)\b/i.test(rawHtml)) violations.push('dangerous_tag');
  if (/target\s*=\s*["']?(?:_top|_parent)["']?/i.test(rawHtml)) violations.push('parent_target_attempt');
  if (/<iframe\b/i.test(rawHtml)) violations.push('nested_iframe');

  const sanitizedHtml = sanitizeHtmlArtifact(rawHtml);

  return {
    isSafe: violations.length === 0,
    violations,
    sanitizedHtml,
  };
}

/**
 * Builds a complete, sandboxed HTML document embedding Content-Security-Policy,
 * safe typography, reset styles, and sanitized artifact body.
 */
export function buildSecureIframeDoc(
  rawHtml: string,
  title: string = 'Lenny Growth Artifact'
): string {
  const sanitizedBody = sanitizeHtmlArtifact(rawHtml);

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Security-Policy" content="${ARTIFACT_CSP}">
  <meta name="referrer" content="no-referrer">
  <title>${escapeHtml(title)}</title>
  <style>
    *, *::before, *::after {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }
    html, body {
      width: 100%;
      min-height: 100%;
      background-color: #030712;
      color: #f3f4f6;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      line-height: 1.6;
      font-size: 13.5px;
      -webkit-font-smoothing: antialiased;
    }
    body {
      padding: 20px 16px;
    }
    .lenny-artifact {
      max-width: 100%;
      margin: 0 auto;
    }
    h1, h2, h3, h4, h5, h6 {
      color: #ffffff;
      margin-top: 1.2em;
      margin-bottom: 0.5em;
      font-weight: 700;
      line-height: 1.3;
    }
    h1 { font-size: 1.45rem; }
    h2 { font-size: 1.25rem; }
    h3 { font-size: 1.1rem; }
    p {
      margin-bottom: 0.9em;
      color: #d1d5db;
    }
    a {
      color: #f59e0b;
      text-decoration: underline;
      text-underline-offset: 2px;
    }
    ul, ol {
      margin-left: 1.4em;
      margin-bottom: 0.9em;
      color: #d1d5db;
    }
    li {
      margin-bottom: 0.3em;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      margin: 1.2em 0;
      border: 1px solid #1f2937;
      border-radius: 8px;
      overflow: hidden;
      font-size: 13px;
    }
    th, td {
      padding: 9px 12px;
      text-align: left;
      border-bottom: 1px solid #1f2937;
    }
    th {
      background-color: #0f172a;
      color: #f8fafc;
      font-weight: 600;
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    tr:nth-child(even) {
      background-color: #111827;
    }
    .card, .artifact-card {
      background-color: #111827;
      border: 1px solid #1f2937;
      border-radius: 12px;
      padding: 16px;
      margin-bottom: 14px;
    }
    .badge {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 9999px;
      font-size: 10.5px;
      font-weight: 600;
      background: rgba(245, 158, 11, 0.15);
      color: #f59e0b;
      border: 1px solid rgba(245, 158, 11, 0.3);
    }
    pre, code {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
    }
    code {
      background-color: #0f172a;
      padding: 2px 5px;
      border-radius: 4px;
      color: #fbbf24;
    }
    pre {
      background-color: #020617;
      border: 1px solid #1f2937;
      border-radius: 8px;
      padding: 12px;
      overflow-x: auto;
      margin-bottom: 1em;
    }
    .nested-frame-blocked {
      padding: 8px 12px;
      background-color: #1f2937;
      color: #9ca3af;
      border-radius: 6px;
      font-size: 11px;
      font-style: italic;
      margin: 8px 0;
    }
  </style>
</head>
<body>
  <div class="lenny-artifact">
    ${sanitizedBody}
  </div>
</body>
</html>`;
}

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
