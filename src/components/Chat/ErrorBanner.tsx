import React from 'react';
import { AlertTriangle, RefreshCw, ArrowRight, X } from 'lucide-react';
import { UIErrorState, ModelProvider } from '../../types';

interface ErrorBannerProps {
  errorState: UIErrorState;
  onDismiss: () => void;
  onSwitchProvider?: (provider: ModelProvider) => void;
  onRetry?: () => void;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({
  errorState,
  onDismiss,
  onSwitchProvider,
  onRetry,
}) => {
  if (!errorState.hasError) return null;

  return (
    <div
      id="chat-error-banner"
      className="p-3.5 sm:p-4 rounded-2xl bg-rose-950/40 border border-rose-800/80 text-xs text-rose-200 flex items-start justify-between gap-3 shadow-lg animate-fade-in"
      role="alert"
    >
      <div className="flex items-start gap-3 min-w-0">
        <div className="w-8 h-8 rounded-xl bg-rose-900/50 border border-rose-700/60 flex items-center justify-center shrink-0 text-rose-400">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div>
          <h3 className="font-semibold text-rose-100 text-xs sm:text-sm">{errorState.title}</h3>
          <p className="text-[12px] text-rose-200/80 mt-0.5 leading-relaxed">
            {errorState.message}
          </p>

          {/* Actionable button if provider switch or retry available */}
          <div className="mt-2.5 flex items-center gap-2">
            {errorState.actionProvider && onSwitchProvider && (
              <button
                id="btn-error-switch-provider"
                onClick={() => onSwitchProvider(errorState.actionProvider!)}
                className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white font-medium rounded-lg text-xs flex items-center gap-1.5 shadow-sm transition-colors focus:outline-none focus:ring-2 focus:ring-rose-400"
              >
                <span>{errorState.actionLabel || `Switch to ${errorState.actionProvider}`}</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            )}

            {onRetry && (
              <button
                id="btn-error-retry"
                onClick={onRetry}
                className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium rounded-lg text-xs flex items-center gap-1.5 transition-colors"
              >
                <RefreshCw className="w-3 h-3" />
                <span>Try Again</span>
              </button>
            )}
          </div>
        </div>
      </div>

      <button
        id="btn-dismiss-error"
        onClick={onDismiss}
        className="p-1 text-rose-400 hover:text-rose-100 rounded-lg shrink-0"
        aria-label="Dismiss error notification"
      >
        <X className="w-4 h-4" />
      </button>
    </div>
  );
};
