import React from 'react';
import { Plus, MessageSquare, Database, Sparkles, X, Trash2, Clock } from 'lucide-react';
import { Session } from '../../types';

interface SessionSidebarProps {
  sessions: Session[];
  activeSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onNewChat: () => void;
  onDeleteSession?: (sessionId: string) => void;
  isMobileOpen: boolean;
  onCloseMobile: () => void;
}

export const SessionSidebar: React.FC<SessionSidebarProps> = ({
  sessions,
  activeSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  isMobileOpen,
  onCloseMobile,
}) => {
  const formatTime = (isoString: string) => {
    try {
      const d = new Date(isoString);
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {isMobileOpen && (
        <div
          id="mobile-sidebar-backdrop"
          onClick={onCloseMobile}
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
          aria-hidden="true"
        />
      )}

      <aside
        id="session-sidebar"
        className={`fixed lg:static top-0 bottom-0 left-0 z-50 w-72 lg:w-64 xl:w-72 bg-slate-900 border-r border-slate-800/80 flex flex-col transition-transform duration-200 ease-in-out ${
          isMobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
        aria-label="Chat Sessions Sidebar"
      >
        {/* Sidebar Header & New Chat Button */}
        <div className="p-3 border-b border-slate-800/60">
          <div className="flex items-center justify-between lg:hidden mb-2 px-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
              Conversations
            </span>
            <button
              id="btn-close-mobile-sidebar"
              onClick={onCloseMobile}
              className="p-1 text-slate-400 hover:text-slate-100 rounded-lg"
              aria-label="Close Sidebar"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <button
            id="btn-new-chat"
            onClick={() => {
              onNewChat();
              onCloseMobile();
            }}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs rounded-xl shadow-md shadow-amber-500/10 transition-all duration-150 active:scale-[0.98] focus:outline-none focus:ring-2 focus:ring-amber-500/50"
          >
            <Plus className="w-4 h-4 stroke-[2.5]" />
            <span>New Growth Chat</span>
          </button>
        </div>

        {/* Sessions List */}
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          <div className="px-2 py-1.5 flex items-center justify-between text-[11px] font-medium text-slate-400 uppercase tracking-wider">
            <span>Recent Sessions</span>
            <span className="font-mono text-[10px] text-slate-400 bg-slate-800/60 px-1.5 py-0.5 rounded">
              {sessions.length}
            </span>
          </div>

          {sessions.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-400">
              No saved sessions yet. Start a new chat!
            </div>
          ) : (
            sessions.map((session) => {
              const isActive = session.id === activeSessionId;
              return (
                <div
                  key={session.id}
                  id={`session-item-${session.id}`}
                  className={`group relative flex items-start gap-2.5 p-2.5 rounded-xl text-left cursor-pointer transition-all duration-150 ${
                    isActive
                      ? 'bg-slate-800/90 text-slate-100 border border-slate-700/60 shadow-sm'
                      : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200 border border-transparent'
                  }`}
                  onClick={() => {
                    onSelectSession(session.id);
                    onCloseMobile();
                  }}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      onSelectSession(session.id);
                      onCloseMobile();
                    }
                  }}
                >
                  <MessageSquare
                    className={`w-4 h-4 mt-0.5 shrink-0 ${
                      isActive ? 'text-amber-400' : 'text-slate-400 group-hover:text-slate-400'
                    }`}
                  />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium truncate leading-snug text-slate-200">
                      {session.title || 'Untitled Session'}
                    </p>
                    <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-400">
                      <span className="flex items-center gap-1 font-mono">
                        <Clock className="w-2.5 h-2.5" />
                        {formatTime(session.updated_at)}
                      </span>
                      <span>•</span>
                      <span>{session.message_count} msg</span>
                    </div>
                  </div>

                  {onDeleteSession && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteSession(session.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-rose-400 rounded transition-opacity"
                      aria-label={`Delete session ${session.title}`}
                      title="Delete conversation"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              );
            })
          )}
        </div>

        {/* Knowledge Base Status Footer */}
        <div className="p-3 border-t border-slate-800/60 bg-slate-950/40">
          <div className="bg-slate-950 border border-slate-800/80 rounded-xl p-2.5">
            <div className="flex items-center justify-between mb-1.5">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-300">
                <Database className="w-3 h-3 text-amber-400" />
                <span>Knowledge Base</span>
              </div>
              <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-mono">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                pgvector
              </span>
            </div>
            <p className="text-[10px] text-slate-400 leading-relaxed font-mono">
              54 episodes indexed • Chunk size 450 tokens • Cosine similarity
            </p>
          </div>
        </div>
      </aside>
    </>
  );
};
