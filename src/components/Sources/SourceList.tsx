import React from 'react';
import { BookOpen, CheckCircle2, AlertCircle } from 'lucide-react';
import { Source, GroundedState } from '../../types';
import { SourceCard } from './SourceCard';

interface SourceListProps {
  sources: Source[];
  groundedState?: GroundedState;
}

export const SourceList: React.FC<SourceListProps> = ({ sources, groundedState = 'sufficient' }) => {
  if (groundedState === 'insufficient' || (!sources.length && groundedState !== 'none')) {
    return (
      <div className="mt-3 p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-xs text-amber-300 flex items-start gap-2">
        <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold block">Insufficient Evidence Detected</span>
          <p className="text-[11px] text-amber-200/80 mt-0.5">
            The retrieval engine queried pgvector embeddings but did not find high-confidence transcript evidence matching this prompt.
          </p>
        </div>
      </div>
    );
  }

  if (!sources || sources.length === 0) {
    return null;
  }

  return (
    <div className="mt-4 pt-3 border-t border-slate-800/80">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-300">
          <BookOpen className="w-3.5 h-3.5 text-amber-400" />
          <span>Supporting Transcript Sources</span>
        </div>
        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400 font-medium">
          <CheckCircle2 className="w-3 h-3" />
          <span>Grounded in {sources.length} {sources.length === 1 ? 'source' : 'sources'}</span>
        </span>
      </div>

      <div className="space-y-1.5">
        {sources.map((src, idx) => (
          <SourceCard key={src.id || idx} source={src} index={idx} />
        ))}
      </div>
    </div>
  );
};
