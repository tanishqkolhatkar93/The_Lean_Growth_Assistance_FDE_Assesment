import React, { useState, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  FileText,
  Code2,
  Copy,
  Check,
  ShieldCheck,
  X,
  ExternalLink,
  Download,
  Eye,
  Maximize2,
  Minimize2,
  FileCode,
  Lock,
  Info,
} from 'lucide-react';
import { Artifact } from '../../types';
import {
  buildSecureIframeDoc,
  auditHtmlArtifact,
  ARTIFACT_CSP,
} from '../../utils/sanitizer';

interface ArtifactViewerProps {
  artifact: Artifact | null;
  isOpen: boolean;
  onClose: () => void;
  onSelectRelatedMessage?: (messageId: string) => void;
}

export const ArtifactViewer: React.FC<ArtifactViewerProps> = ({
  artifact,
  isOpen,
  onClose,
}) => {
  const [viewMode, setViewMode] = useState<'preview' | 'source'>('preview');
  const [copied, setCopied] = useState<boolean>(false);
  const [isExpanded, setIsExpanded] = useState<boolean>(false);
  const [showSecurityDetails, setShowSecurityDetails] = useState<boolean>(false);

  // Memoize security audit and secure iframe document
  const securityAudit = useMemo(() => {
    if (!artifact || artifact.type !== 'html') return null;
    return auditHtmlArtifact(artifact.content);
  }, [artifact]);

  const secureIframeDoc = useMemo(() => {
    if (!artifact || artifact.type !== 'html') return '';
    return buildSecureIframeDoc(artifact.content, artifact.title);
  }, [artifact]);

  if (!isOpen) return null;

  const handleCopy = async () => {
    if (!artifact?.content) return;
    try {
      await navigator.clipboard.writeText(artifact.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy to clipboard', err);
    }
  };

  const handleDownload = () => {
    if (!artifact) return;
    const extension = artifact.type === 'html' ? 'html' : 'md';
    const contentToDownload = artifact.type === 'html' ? secureIframeDoc : artifact.content;
    const blob = new Blob([contentToDownload], {
      type: artifact.type === 'html' ? 'text/html;charset=utf-8;' : 'text/markdown;charset=utf-8;',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${artifact.title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.${extension}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div
      id="artifact-viewer-panel"
      className={`fixed inset-y-0 right-0 z-40 bg-slate-900 border-l border-slate-800 flex flex-col shadow-2xl transition-all duration-200 ease-in-out ${
        isExpanded ? 'w-full lg:w-3/4' : 'w-full md:w-[480px] lg:w-[45%] xl:w-[48%]'
      }`}
      role="region"
      aria-label="Artifact Viewer"
    >
      {/* Viewer Header */}
      <div className="h-16 px-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/70 shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400 shrink-0">
            {artifact?.type === 'html' ? <FileCode className="w-4 h-4" /> : <FileText className="w-4 h-4" />}
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h2 className="text-xs font-semibold text-slate-100 truncate" id="artifact-title">
                {artifact?.title || 'Artifact Viewer'}
              </h2>
              {artifact && (
                <span
                  id="artifact-type-badge"
                  className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-amber-400 border border-slate-700 uppercase"
                >
                  {artifact.type}
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-400 font-mono">
              {artifact?.word_count ? `${artifact.word_count} words` : 'Generated Document'} • Defense-in-depth Sandbox
            </p>
          </div>
        </div>

        {/* Header Actions */}
        <div className="flex items-center gap-1.5">
          {artifact && (
            <>
              {/* Tab Selector: Preview vs Source */}
              <div className="flex items-center bg-slate-950 p-1 rounded-lg border border-slate-800 mr-1">
                <button
                  id="tab-artifact-preview"
                  onClick={() => setViewMode('preview')}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium transition-colors ${
                    viewMode === 'preview'
                      ? 'bg-slate-800 text-slate-100 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                  aria-selected={viewMode === 'preview'}
                >
                  <Eye className="w-3 h-3" />
                  <span>Preview</span>
                </button>
                <button
                  id="tab-artifact-source"
                  onClick={() => setViewMode('source')}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium transition-colors ${
                    viewMode === 'source'
                      ? 'bg-slate-800 text-slate-100 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                  aria-selected={viewMode === 'source'}
                >
                  <Code2 className="w-3 h-3" />
                  <span>Source</span>
                </button>
              </div>

              <button
                id="btn-copy-artifact"
                onClick={handleCopy}
                className="p-1.5 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition-colors"
                title="Copy content"
                aria-label="Copy artifact content"
              >
                {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
              </button>

              <button
                id="btn-download-artifact"
                onClick={handleDownload}
                className="p-1.5 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition-colors hidden sm:block"
                title="Download file"
                aria-label="Download artifact file"
              >
                <Download className="w-4 h-4" />
              </button>

              <button
                id="btn-expand-artifact"
                onClick={() => setIsExpanded(!isExpanded)}
                className="p-1.5 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition-colors hidden lg:block"
                title={isExpanded ? 'Restore width' : 'Expand width'}
                aria-label={isExpanded ? 'Restore width' : 'Expand width'}
              >
                {isExpanded ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
              </button>
            </>
          )}

          <button
            id="btn-close-artifact-viewer"
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition-colors"
            aria-label="Close Artifact Panel"
            title="Close viewer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Defense-in-Depth Security Banner */}
      <div className="px-4 py-2 bg-slate-950 border-b border-slate-800 flex items-center justify-between text-[11px] font-mono shrink-0">
        <div className="flex items-center gap-1.5 text-emerald-400">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span className="font-medium">Sandbox Active</span>
          <span className="text-slate-500">•</span>
          <span className="text-slate-400">Defense in Depth</span>
        </div>
        <button
          id="btn-toggle-security-policy"
          onClick={() => setShowSecurityDetails(!showSecurityDetails)}
          className="flex items-center gap-1 text-[10px] text-amber-400/90 hover:text-amber-300 transition-colors"
          title="Inspect active sandbox policy"
        >
          <Lock className="w-3 h-3" />
          <span>{showSecurityDetails ? 'Hide Policy' : 'Security Policy'}</span>
        </button>
      </div>

      {/* Security Policy Details Panel (Expandable) */}
      {showSecurityDetails && (
        <div id="security-policy-details" className="p-3 bg-slate-950/90 border-b border-slate-800 text-[11px] font-mono text-slate-300 space-y-1.5">
          <div className="flex items-center justify-between text-amber-400 font-semibold text-[10px] uppercase tracking-wider">
            <span>Enforced Multi-Tier Isolation</span>
            <span>Zero Untrusted Script Execution</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[10px] text-slate-400">
            <div className="bg-slate-900/80 p-2 rounded border border-slate-800">
              <p className="text-emerald-400 font-medium">1. Content Sanitization</p>
              <p>Strips &lt;script&gt;, on* handlers, javascript: URIs, &lt;object&gt;, &lt;embed&gt;, &lt;applet&gt;, &lt;base&gt;, &lt;form&gt;.</p>
            </div>
            <div className="bg-slate-900/80 p-2 rounded border border-slate-800">
              <p className="text-emerald-400 font-medium">2. Content Security Policy (CSP)</p>
              <p className="truncate" title={ARTIFACT_CSP}>default-src &apos;none&apos;; style-src &apos;unsafe-inline&apos;; sandbox;</p>
            </div>
            <div className="bg-slate-900/80 p-2 rounded border border-slate-800">
              <p className="text-emerald-400 font-medium">3. Sandboxed Iframe</p>
              <p>sandbox=&quot;&quot; (omits allow-scripts, allow-same-origin, allow-top-navigation).</p>
            </div>
            <div className="bg-slate-900/80 p-2 rounded border border-slate-800">
              <p className="text-emerald-400 font-medium">4. Parent Boundary Protection</p>
              <p>Prevents window.parent traversal, cookie leakage, and top-level redirects.</p>
            </div>
          </div>
        </div>
      )}

      {/* Artifact Body Content */}
      <div className="flex-1 overflow-y-auto p-4 sm:p-6 bg-slate-950/40" id="artifact-content-container">
        {!artifact ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-400 space-y-3">
            <div className="w-12 h-12 rounded-2xl bg-slate-800/80 border border-slate-700 flex items-center justify-center text-slate-400">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-300">No artifact selected</p>
              <p className="text-xs text-slate-400 max-w-xs mt-1">
                Ask the assistant to generate a Ship 30 essay, an onboarding matrix, or an HTML growth component.
              </p>
            </div>
          </div>
        ) : viewMode === 'source' ? (
          <div className="h-full" id="artifact-source-view">
            <div className="flex items-center justify-between mb-2 text-[11px] font-mono text-slate-400">
              <span>Raw {artifact.type.toUpperCase()} Source</span>
              <span>{artifact.content.length} characters</span>
            </div>
            <pre className="p-4 bg-slate-950 border border-slate-800 rounded-xl font-mono text-xs text-slate-300 overflow-x-auto whitespace-pre-wrap leading-relaxed select-all">
              {artifact.content}
            </pre>
          </div>
        ) : artifact.type === 'html' ? (
          <div className="h-full min-h-[440px] rounded-xl overflow-hidden border border-slate-800 bg-slate-950 shadow-inner flex flex-col" id="artifact-preview-html">
            <iframe
              id="sandboxed-artifact-frame"
              title={artifact.title}
              srcDoc={secureIframeDoc}
              sandbox=""
              referrerPolicy="no-referrer"
              className="w-full flex-1 min-h-[480px] border-0 bg-transparent"
            />
          </div>
        ) : (
          <div className="max-w-2xl mx-auto bg-slate-900 border border-slate-800/90 rounded-2xl p-6 sm:p-8 shadow-xl" id="artifact-preview-markdown">
            <article className="prose-lenny">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  code({ className, children, ...props }) {
                    const isInline = !className;
                    if (isInline) {
                      return (
                        <code className="bg-slate-950 text-amber-300 px-1.5 py-0.5 rounded text-[12px] font-mono" {...props}>
                          {children}
                        </code>
                      );
                    }
                    return (
                      <div className="my-3 rounded-lg overflow-hidden border border-slate-800 bg-slate-950">
                        <div className="px-3 py-1.5 bg-slate-900 border-b border-slate-800 text-[10px] font-mono text-slate-400 flex items-center justify-between">
                          <span>Snippet</span>
                        </div>
                        <pre className="p-3 text-xs font-mono text-slate-200 overflow-x-auto">
                          <code {...props}>{children}</code>
                        </pre>
                      </div>
                    );
                  },
                }}
              >
                {artifact.content}
              </ReactMarkdown>
            </article>
          </div>
        )}
      </div>

      {/* Footer Info */}
      {artifact && (
        <div className="px-4 py-2.5 border-t border-slate-800/80 bg-slate-950/80 flex items-center justify-between text-[11px] text-slate-400 shrink-0">
          <span>Created: {new Date(artifact.created_at).toLocaleString()}</span>
          <span className="font-mono text-[10px] text-amber-400/90">
            {artifact.type === 'markdown' ? 'Ship 30 Skill Engine' : 'HTML Artifact Engine'}
          </span>
        </div>
      )}
    </div>
  );
};
