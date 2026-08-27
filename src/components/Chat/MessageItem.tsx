import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Sparkles,
  User,
  Copy,
  Check,
  Cpu,
  Cloud,
  FileCode,
  FileText,
  Clock,
  Layers,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
} from 'lucide-react';
import { Message, Artifact } from '../../types';
import { SourceList } from '../Sources/SourceList';

interface MessageItemProps {
  message: Message;
  onOpenArtifact?: (artifact: Artifact) => void;
}

export const MessageItem: React.FC<MessageItemProps> = ({ message, onOpenArtifact }) => {
  const [copied, setCopied] = useState<boolean>(false);
  const isUser = message.role === 'user';

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy message', err);
    }
  };

  if (isUser) {
    return (
      <div
        id={`msg-${message.id}`}
        className="flex justify-end mb-4 group animate-fade-in"
      >
        <div className="max-w-2xl bg-amber-500/10 border border-amber-500/20 text-slate-100 rounded-2xl rounded-tr-sm p-4 text-xs sm:text-sm leading-relaxed shadow-sm">
          <div className="flex items-center justify-between gap-4 mb-1.5 text-[10px] font-mono text-amber-400">
            <span className="flex items-center gap-1 font-semibold uppercase tracking-wider">
              <User className="w-3 h-3" />
              You
            </span>
            <span className="text-slate-400">
              {new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          </div>
          <p className="whitespace-pre-wrap font-sans text-slate-100 text-[13px] sm:text-sm">
            {message.content}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      id={`msg-${message.id}`}
      className="flex flex-col mb-6 group animate-fade-in"
    >
      <div className="max-w-3xl bg-slate-900 border border-slate-800/90 rounded-2xl rounded-tl-sm p-4 sm:p-5 text-xs sm:text-sm leading-relaxed shadow-md">
        {/* Assistant Header & Meta */}
        <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-3 border-b border-slate-800/80">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-md bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400">
              <Sparkles className="w-3.5 h-3.5" />
            </div>
            <span className="font-semibold text-slate-200 text-xs">
              Lenny Growth Assistant
            </span>

            {/* Provider Tag */}
            {message.llm_provider && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-mono bg-slate-950 text-slate-300 border border-slate-800">
                {message.llm_provider === 'ollama' ? (
                  <Cpu className="w-2.5 h-2.5 text-amber-400" />
                ) : (
                  <Cloud className="w-2.5 h-2.5 text-sky-400" />
                )}
                <span>{message.llm_model || message.llm_provider}</span>
              </span>
            )}

            {/* Skill Used Badge */}
            {message.skill_used && message.skill_used !== 'qa' && (
              <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-amber-500/10 text-amber-400 border border-amber-500/20 uppercase">
                Skill: {message.skill_used === 'ship30' ? 'Ship 30 Essay' : 'Artifact Generator'}
              </span>
            )}
          </div>

          <div className="flex items-center gap-3 text-[10px] text-slate-400 font-mono">
            {message.latency_ms && (
              <span className="flex items-center gap-1">
                <Clock className="w-2.5 h-2.5" />
                {message.latency_ms}ms
              </span>
            )}

            <button
              id={`btn-copy-msg-${message.id}`}
              onClick={handleCopy}
              className="p-1 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded transition-colors"
              title="Copy answer"
              aria-label="Copy response"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {/* Grounding Status Indicator */}
        {message.grounded_state === 'sufficient' && (
          <div className="mb-3 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-[11px] font-medium text-emerald-400">
            <CheckCircle2 className="w-3 h-3" />
            <span>Grounded in {message.sources?.length || 0} transcript sources</span>
          </div>
        )}

        {message.grounded_state === 'insufficient' && (
          <div className="mb-3 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-amber-500/10 border border-amber-500/20 text-[11px] font-medium text-amber-300">
            <AlertCircle className="w-3 h-3" />
            <span>Insufficient transcript evidence (no hallucinated citations)</span>
          </div>
        )}

        {/* Main Answer Content (Markdown formatted) */}
        <div className="prose-lenny text-slate-200">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        </div>

        {/* Associated Artifact Button (if available) */}
        {message.artifact && onOpenArtifact && (
          <div className="mt-4 pt-3 border-t border-slate-800/80">
            <button
              id={`btn-view-artifact-${message.artifact.id}`}
              onClick={() => onOpenArtifact(message.artifact!)}
              className="w-full flex items-center justify-between p-3 rounded-xl bg-slate-950 border border-amber-500/30 hover:border-amber-500/60 hover:bg-slate-950/80 text-left transition-all duration-150 group"
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-7 h-7 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center shrink-0">
                  {message.artifact.type === 'html' ? (
                    <FileCode className="w-4 h-4" />
                  ) : (
                    <Layers className="w-4 h-4" />
                  )}
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-xs text-amber-300 group-hover:text-amber-200 truncate">
                      {message.artifact.title}
                    </span>
                    <span className="px-1.5 py-0.2 rounded text-[9px] font-mono uppercase bg-slate-800 text-slate-300">
                      {message.artifact.type}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 font-mono mt-0.5">
                    {message.artifact.word_count ? `${message.artifact.word_count} words • ` : ''}
                    Click to open in Artifact Viewer
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-1 text-xs text-amber-400 font-medium pl-2 shrink-0">
                <span>View Artifact</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </div>
            </button>
          </div>
        )}

        {/* Supporting Sources List */}
        {message.sources && message.sources.length > 0 && (
          <SourceList sources={message.sources} groundedState={message.grounded_state} />
        )}
      </div>
    </div>
  );
};
