import React from 'react';
import { Sparkles, ArrowRight, BookOpen, Layers, Zap, Users } from 'lucide-react';
import { PromptExample } from '../../types';

interface EmptyStateProps {
  examples: PromptExample[];
  onSelectPrompt: (promptText: string) => void;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ examples, onSelectPrompt }) => {
  const getCategoryIcon = (category: string) => {
    switch (category) {
      case 'Retention':
        return <Zap className="w-3.5 h-3.5 text-amber-400" />;
      case 'Growth Teams':
        return <Users className="w-3.5 h-3.5 text-sky-400" />;
      case 'Ship 30 Essay':
        return <Layers className="w-3.5 h-3.5 text-emerald-400" />;
      default:
        return <BookOpen className="w-3.5 h-3.5 text-indigo-400" />;
    }
  };

  return (
    <div
      id="chat-empty-state"
      className="max-w-2xl mx-auto py-8 sm:py-12 px-4 flex flex-col items-center text-center select-none"
    >
      <div className="w-12 h-12 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400 mb-4 shadow-lg shadow-amber-500/5">
        <Sparkles className="w-6 h-6" />
      </div>

      <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-100 font-sans">
        Lenny's Growth Knowledge Base
      </h2>
      <p className="mt-2 text-sm text-slate-400 max-w-lg leading-relaxed">
        Ask strategic product, growth loop, or organizational questions. Answers are directly grounded in podcast transcripts with source citations, Ship 30 essays, and interactive artifacts.
      </p>

      {/* Suggested Starter Prompts */}
      <div className="w-full mt-8 grid grid-cols-1 sm:grid-cols-2 gap-3 text-left">
        {examples.map((ex) => (
          <button
            key={ex.id}
            id={`btn-example-${ex.id}`}
            onClick={() => onSelectPrompt(ex.prompt)}
            className="group p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 hover:border-amber-500/40 hover:bg-slate-850 transition-all duration-150 flex flex-col justify-between text-left focus:outline-none focus:ring-2 focus:ring-amber-500/50"
          >
            <div>
              <div className="flex items-center gap-1.5 text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
                {getCategoryIcon(ex.category)}
                <span>{ex.category}</span>
              </div>
              <p className="text-xs font-medium text-slate-200 group-hover:text-amber-300 transition-colors line-clamp-2 leading-snug">
                {ex.title}
              </p>
            </div>

            <div className="mt-3 pt-2 border-t border-slate-800/60 flex items-center justify-between text-[11px] text-slate-400 group-hover:text-slate-300">
              <span className="truncate max-w-[200px] font-mono text-[10px]">
                {ex.prompt.slice(0, 45)}...
              </span>
              <ArrowRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-amber-400 group-hover:translate-x-0.5 transition-all shrink-0 ml-1" />
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};
