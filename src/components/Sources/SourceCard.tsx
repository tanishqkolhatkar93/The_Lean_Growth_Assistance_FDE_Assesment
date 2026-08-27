import React, { useState } from 'react';
import { ChevronDown, ChevronUp, ExternalLink, Mic, Quote, Sparkles } from 'lucide-react';
import { Source } from '../../types';

interface SourceCardProps {
  source: Source;
  index: number;
}

export const SourceCard: React.FC<SourceCardProps> = ({ source, index }) => {
  const [isExpanded, setIsExpanded] = useState<boolean>(false);

  const relevancePct = Math.round(source.relevance_score * 100);

  return (
    <div
      id={`source-card-${source.id}`}
      className="border border-slate-800 bg-slate-900/80 rounded-xl overflow-hidden text-xs transition-all duration-150 hover:border-slate-700"
    >
      {/* Summary Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-3 py-2 flex items-center justify-between text-left gap-2 focus:outline-none focus:bg-slate-800/60"
        aria-expanded={isExpanded}
        aria-controls={`source-content-${source.id}`}
      >
        <div className="flex items-center gap-2 min-w-0">
          <span className="w-4 h-4 rounded bg-slate-800 text-slate-400 font-mono text-[10px] flex items-center justify-center shrink-0">
            {index + 1}
          </span>
          <Mic className="w-3.5 h-3.5 text-amber-400 shrink-0" />
          <div className="min-w-0">
            <span className="font-semibold text-slate-200 truncate block">
              {source.guest}
            </span>
            <span className="text-[10px] text-slate-400 truncate block">
              {source.episode_title}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            {relevancePct}% match
          </span>
          {isExpanded ? (
            <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
          ) : (
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          )}
        </div>
      </button>

      {/* Expanded Transcript Evidence */}
      {isExpanded && (
        <div
          id={`source-content-${source.id}`}
          className="px-3 pb-3 pt-1 border-t border-slate-800/80 bg-slate-950/60"
        >
          <div className="flex items-start gap-2 my-2 text-slate-300 italic font-serif text-[13px] leading-relaxed pl-2 border-l-2 border-amber-500/60">
            <Quote className="w-3 h-3 text-amber-400 shrink-0 mt-1 not-italic" />
            <p>"{source.content}"</p>
          </div>

          <div className="mt-2.5 pt-2 border-t border-slate-800/60 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400 font-mono">
            <div className="flex items-center gap-2">
              <span className="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">
                Chunk: {source.chunk_id}
              </span>
              {source.timestamp_hint && (
                <span className="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800 text-amber-300">
                  Ep. Timestamp: {source.timestamp_hint}
                </span>
              )}
            </div>

            {source.source_url && (
              <a
                href={source.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 text-amber-400 hover:text-amber-300 hover:underline"
              >
                <span>View Full Transcript</span>
                <ExternalLink className="w-2.5 h-2.5" />
              </a>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
