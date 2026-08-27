import React from 'react';
import { Sparkles, Database, FileText, Loader2, Search } from 'lucide-react';
import { LoadingStageInfo } from '../../types';

interface LoadingStateProps {
  stageInfo: LoadingStageInfo;
}

export const LoadingState: React.FC<LoadingStateProps> = ({ stageInfo }) => {
  const getStageIcon = () => {
    switch (stageInfo.stage) {
      case 'searching':
        return <Search className="w-4 h-4 text-amber-400 animate-pulse" />;
      case 'evaluating':
        return <Database className="w-4 h-4 text-sky-400 animate-pulse" />;
      case 'artifact':
        return <FileText className="w-4 h-4 text-emerald-400 animate-pulse" />;
      default:
        return <Loader2 className="w-4 h-4 text-amber-400 animate-spin" />;
    }
  };

  return (
    <div
      id="chat-loading-state"
      className="p-4 rounded-2xl bg-slate-900 border border-slate-800 text-xs text-slate-300 max-w-xl animate-fade-in shadow-md"
      role="status"
      aria-live="polite"
    >
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-center shrink-0">
          {getStageIcon()}
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-1">
            <span className="font-semibold text-slate-200">
              {stageInfo.statusText || 'Searching Lenny’s Podcast transcripts...'}
            </span>
            <span className="font-mono text-[10px] text-amber-400 uppercase tracking-wider">
              {stageInfo.stage}
            </span>
          </div>

          {/* Dynamic Progress Bar Indicator */}
          <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
            <div
              className="bg-gradient-to-r from-amber-500 to-amber-300 h-full rounded-full animate-pulse transition-all duration-300"
              style={{
                width:
                  stageInfo.stage === 'searching'
                    ? '35%'
                    : stageInfo.stage === 'evaluating'
                    ? '65%'
                    : stageInfo.stage === 'artifact'
                    ? '90%'
                    : '85%',
              }}
            />
          </div>
        </div>
      </div>

      <div className="mt-2.5 pt-2 border-t border-slate-800/60 flex items-center justify-between text-[10px] text-slate-400 font-mono">
        <span>Embedding lookup: pgvector cosine similarity</span>
        <span>Isolated Sandbox Ready</span>
      </div>
    </div>
  );
};
