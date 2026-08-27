import React from 'react';
import { Sparkles, Cpu, Cloud, PanelRightClose, PanelRightOpen, Menu, Layers, AlertTriangle } from 'lucide-react';
import { ModelOption, ModelProvider, UIErrorState } from '../../types';

interface HeaderProps {
  selectedModel: ModelProvider;
  modelOptions: ModelOption[];
  onSelectModel: (provider: ModelProvider) => void;
  isArtifactOpen: boolean;
  onToggleArtifact: () => void;
  hasActiveArtifact: boolean;
  onToggleMobileSidebar: () => void;
  errorState: UIErrorState;
  onSimulateState?: (type: 'normal' | 'loading' | 'insufficient' | 'ollama_error' | 'gemini_error') => void;
}

export const Header: React.FC<HeaderProps> = ({
  selectedModel,
  modelOptions,
  onSelectModel,
  isArtifactOpen,
  onToggleArtifact,
  hasActiveArtifact,
  onToggleMobileSidebar,
  errorState,
  onSimulateState,
}) => {
  const currentModelOption = modelOptions.find((m) => m.provider === selectedModel) || modelOptions[0];

  return (
    <header
      id="app-header"
      className="h-16 border-b border-slate-800/80 bg-slate-900/90 backdrop-blur-md px-4 flex items-center justify-between shrink-0 z-30 select-none"
    >
      {/* Brand & Left Controls */}
      <div className="flex items-center gap-3">
        <button
          id="btn-mobile-sidebar-toggle"
          onClick={onToggleMobileSidebar}
          className="lg:hidden p-2 text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 rounded-lg focus:outline-none focus:ring-2 focus:ring-amber-500/50"
          aria-label="Toggle Sessions Menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-500 to-amber-700 flex items-center justify-center shadow-lg shadow-amber-500/20 text-slate-950 font-bold text-base">
            <Sparkles className="w-4 h-4 text-slate-950 fill-slate-950" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-semibold tracking-tight text-slate-100 font-sans">
                The Lenny Growth Assistant
              </h1>
              <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded text-[10px] font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
                Grounded Knowledge
              </span>
            </div>
            <p className="text-[11px] text-slate-400 font-mono hidden md:block">
              54+ Transcript Ep. Indexed • pgvector • Ship 30 Skill
            </p>
          </div>
        </div>
      </div>

      {/* Model Selector & Actions */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* State Simulator (Helpful for rapid evaluation & testing states) */}
        {onSimulateState && (
          <div className="hidden xl:flex items-center gap-1 bg-slate-950/60 border border-slate-800 rounded-lg p-1 text-xs">
            <span className="text-[10px] font-mono text-slate-400 px-1.5 uppercase tracking-wider">Demo UI:</span>
            <button
              id="sim-btn-normal"
              onClick={() => onSimulateState('normal')}
              className="px-2 py-0.5 rounded text-[11px] text-slate-300 hover:text-white hover:bg-slate-800 transition-colors"
              title="Normal grounded session"
            >
              Grounded
            </button>
            <button
              id="sim-btn-loading"
              onClick={() => onSimulateState('loading')}
              className="px-2 py-0.5 rounded text-[11px] text-amber-300 hover:bg-slate-800 transition-colors"
              title="Simulate Multi-stage Retrieval & Generation"
            >
              Loading
            </button>
            <button
              id="sim-btn-insufficient"
              onClick={() => onSimulateState('insufficient')}
              className="px-2 py-0.5 rounded text-[11px] text-slate-300 hover:bg-slate-800 transition-colors"
              title="Simulate Insufficient Evidence"
            >
              No Evidence
            </button>
            <button
              id="sim-btn-error"
              onClick={() => onSimulateState('ollama_error')}
              className="px-2 py-0.5 rounded text-[11px] text-rose-300 hover:bg-slate-800 transition-colors"
              title="Simulate Provider Failure"
            >
              Error State
            </button>
          </div>
        )}

        {/* Model Selector Pills */}
        <div
          id="model-selector"
          role="radiogroup"
          aria-label="Select LLM Provider"
          className="flex items-center bg-slate-950/80 p-1 rounded-xl border border-slate-800"
        >
          {modelOptions.map((opt) => {
            const isSelected = selectedModel === opt.provider;
            const isOllama = opt.provider === 'ollama';
            return (
              <button
                key={opt.provider}
                id={`model-opt-${opt.provider}`}
                role="radio"
                aria-checked={isSelected}
                onClick={() => onSelectModel(opt.provider)}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-amber-500/50 ${
                  isSelected
                    ? 'bg-slate-800 text-slate-100 shadow-sm border border-slate-700/60'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60'
                }`}
                title={opt.description}
              >
                {isOllama ? (
                  <Cpu className={`w-3.5 h-3.5 ${isSelected ? 'text-amber-400' : 'text-slate-400'}`} />
                ) : (
                  <Cloud className={`w-3.5 h-3.5 ${isSelected ? 'text-sky-400' : 'text-slate-400'}`} />
                )}
                <span className="hidden sm:inline">{opt.display_name}</span>
                <span className="sm:hidden">{isOllama ? 'Ollama' : 'Gemini'}</span>

                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    opt.status === 'available'
                      ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.6)]'
                      : 'bg-rose-500'
                  }`}
                  aria-hidden="true"
                />
              </button>
            );
          })}
        </div>

        {/* Artifact Viewer Toggle Button */}
        <button
          id="btn-toggle-artifact-viewer"
          onClick={onToggleArtifact}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-amber-500/50 ${
            isArtifactOpen
              ? 'bg-amber-500/10 border-amber-500/30 text-amber-300 shadow-sm'
              : 'bg-slate-950/80 border-slate-800 text-slate-300 hover:bg-slate-900 hover:text-slate-100'
          }`}
          aria-label={isArtifactOpen ? 'Close Artifact Viewer' : 'Open Artifact Viewer'}
          title={isArtifactOpen ? 'Collapse Artifact Viewer' : 'Open Artifact Viewer'}
        >
          <Layers className="w-3.5 h-3.5" />
          <span className="hidden md:inline">Artifact</span>
          {hasActiveArtifact && (
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
          )}
          {isArtifactOpen ? (
            <PanelRightClose className="w-3.5 h-3.5 ml-0.5 text-slate-400" />
          ) : (
            <PanelRightOpen className="w-3.5 h-3.5 ml-0.5 text-slate-400" />
          )}
        </button>
      </div>
    </header>
  );
};
