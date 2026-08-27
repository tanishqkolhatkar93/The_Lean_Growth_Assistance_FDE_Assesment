import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, Layers, Cpu, Cloud, CornerDownLeft } from 'lucide-react';
import { ModelProvider } from '../../types';

interface MessageComposerProps {
  onSendMessage: (content: string, skillHint?: 'qa' | 'ship30' | 'artifact') => void;
  isLoading: boolean;
  selectedModel: ModelProvider;
  disabled?: boolean;
}

export const MessageComposer: React.FC<MessageComposerProps> = ({
  onSendMessage,
  isLoading,
  selectedModel,
  disabled = false,
}) => {
  const [text, setText] = useState<string>('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea based on content
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [text]);

  const handleSubmit = (e?: React.FormEvent, skillHint?: 'qa' | 'ship30' | 'artifact') => {
    if (e) e.preventDefault();
    if (!text.trim() || isLoading || disabled) return;

    onSendMessage(text.trim(), skillHint);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleQuickShip30 = () => {
    if (isLoading || disabled) return;
    const shipPrompt = text.trim()
      ? `Write a Ship 30 for 30–style essay about: ${text.trim()}`
      : 'Write a Ship 30 for 30–style essay synthesizing Elena Verna and Casey Winters’ core lessons on Product-Led Sales.';
    onSendMessage(shipPrompt, 'ship30');
    setText('');
  };

  return (
    <div
      id="message-composer-container"
      className="p-3 sm:p-4 bg-slate-950 border-t border-slate-800/80 shrink-0"
    >
      <div className="max-w-4xl mx-auto">
        <form
          onSubmit={(e) => handleSubmit(e)}
          className="relative bg-slate-900 border border-slate-800 focus-within:border-amber-500/60 focus-within:ring-1 focus-within:ring-amber-500/40 rounded-2xl p-2.5 transition-all shadow-lg"
        >
          {/* Quick Skill Action Tags */}
          <div className="flex items-center justify-between pb-2 mb-1 border-b border-slate-800/60 px-1 text-[11px]">
            <div className="flex items-center gap-1.5 overflow-x-auto">
              <span className="text-slate-400 font-mono text-[10px] uppercase">Quick Skill:</span>
              <button
                type="button"
                id="btn-quick-ship30"
                onClick={handleQuickShip30}
                disabled={isLoading || disabled}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-lg bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/30 text-[10px] font-medium transition-colors disabled:opacity-50"
                title="Trigger Ship 30 for 30 essay generation (~1,250 words)"
              >
                <Layers className="w-2.5 h-2.5" />
                <span>Ship 30 Essay</span>
              </button>
            </div>

            <div className="flex items-center gap-1 text-[10px] font-mono text-slate-400">
              {selectedModel === 'ollama' ? (
                <span className="flex items-center gap-1 text-amber-400">
                  <Cpu className="w-2.5 h-2.5" />
                  Ollama Local
                </span>
              ) : (
                <span className="flex items-center gap-1 text-sky-400">
                  <Cloud className="w-2.5 h-2.5" />
                  Gemini Cloud
                </span>
              )}
            </div>
          </div>

          {/* Textarea Input */}
          <textarea
            ref={textareaRef}
            id="composer-textarea"
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isLoading || disabled}
            placeholder="Ask a product or growth question grounded in Lenny's Podcast knowledge..."
            rows={1}
            className="w-full bg-transparent text-slate-100 placeholder-slate-400 text-xs sm:text-sm resize-none focus:outline-none px-2 py-1 max-h-44 min-h-[38px] leading-relaxed"
            aria-label="Message prompt input"
          />

          {/* Bottom Bar: Hints & Submit */}
          <div className="flex items-center justify-between pt-1 px-1">
            <div className="text-[10px] text-slate-400 font-mono hidden sm:flex items-center gap-1">
              <span>Press</span>
              <kbd className="px-1 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700">Enter ↵</kbd>
              <span>to send,</span>
              <kbd className="px-1 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700">Shift+Enter</kbd>
              <span>for new line</span>
            </div>

            <div className="ml-auto">
              <button
                type="submit"
                id="btn-send-message"
                disabled={!text.trim() || isLoading || disabled}
                className="flex items-center gap-1.5 px-3.5 py-1.5 bg-amber-500 hover:bg-amber-400 disabled:bg-slate-800 disabled:text-slate-400 disabled:cursor-not-allowed text-slate-950 font-semibold text-xs rounded-xl shadow transition-all duration-150 active:scale-95 focus:outline-none focus:ring-2 focus:ring-amber-500/50"
                aria-label="Send message"
              >
                <span>Send</span>
                <Send className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};
