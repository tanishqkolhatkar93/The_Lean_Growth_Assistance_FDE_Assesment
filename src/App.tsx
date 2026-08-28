import React, { useState, useEffect, useCallback } from 'react';
import {
  Session,
  Message,
  Artifact,
  ModelProvider,
  LoadingStageInfo,
  UIErrorState,
  ModelOption,
} from './types';
import {
  MOCK_PROMPT_EXAMPLES,
  MOCK_MODEL_OPTIONS,
} from './mock/mockData';
import {
  apiFetchSessions,
  apiCreateSession,
  apiDeleteSession,
  apiFetchMessages,
  apiSendMessage,
  apiFetchModels,
} from './api/client';
import { Header } from './components/Header/Header';
import { SessionSidebar } from './components/Sidebar/SessionSidebar';
import { ChatArea } from './components/Chat/ChatArea';
import { MessageComposer } from './components/Composer/MessageComposer';
import { ArtifactViewer } from './components/ArtifactViewer/ArtifactViewer';

export default function App() {
  // Real Sessions & Active Session
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>('');
  const [messagesBySession, setMessagesBySession] = useState<Record<string, Message[]>>({});
  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(true);

  // Model & Providers
  const [selectedModel, setSelectedModel] = useState<ModelProvider>('ollama');
  const [modelOptions, setModelOptions] = useState<ModelOption[]>(MOCK_MODEL_OPTIONS);

  // Artifact State
  const [activeArtifact, setActiveArtifact] = useState<Artifact | null>(null);
  const [isArtifactOpen, setIsArtifactOpen] = useState<boolean>(false);

  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState<boolean>(false);

  // Loading Stage State
  const [loadingStage, setLoadingStage] = useState<LoadingStageInfo>({
    isLoading: false,
    stage: 'idle',
    statusText: '',
  });

  // Error State
  const [errorState, setErrorState] = useState<UIErrorState>({
    hasError: false,
    type: 'none',
    title: '',
    message: '',
  });

  // Fetch initial sessions & models from backend
  const loadInitialData = useCallback(async () => {
    setIsInitialLoading(true);
    try {
      // Fetch models
      const models = await apiFetchModels().catch(() => MOCK_MODEL_OPTIONS);
      if (models && models.length > 0) {
        setModelOptions(models);
      }

      // Fetch sessions
      const sessionList = await apiFetchSessions();
      if (sessionList.length > 0) {
        setSessions(sessionList);
        setActiveSessionId(sessionList[0].id);
        // Load messages for first session
        const msgs = await apiFetchMessages(sessionList[0].id);
        setMessagesBySession({ [sessionList[0].id]: msgs });
        // Check for artifact in messages
        const lastWithArt = [...msgs].reverse().find((m) => m.artifact);
        if (lastWithArt?.artifact) {
          setActiveArtifact(lastWithArt.artifact);
          setIsArtifactOpen(true);
        }
      } else {
        // Create first session if none exists
        const newSession = await apiCreateSession('New Growth Chat');
        setSessions([newSession]);
        setActiveSessionId(newSession.id);
        setMessagesBySession({ [newSession.id]: [] });
      }
    } catch (err: any) {
      console.error('Error loading initial data:', err);
      // Fallback initial session if backend just started
      const fallbackSession: Session = {
        id: 'session-default',
        title: 'New Growth Chat',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        message_count: 0,
        preview_text: '',
      };
      setSessions([fallbackSession]);
      setActiveSessionId(fallbackSession.id);
      setMessagesBySession({ [fallbackSession.id]: [] });
    } finally {
      setIsInitialLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  // Load messages when active session changes if not already loaded
  useEffect(() => {
    if (!activeSessionId) return;

    if (!messagesBySession[activeSessionId]) {
      apiFetchMessages(activeSessionId)
        .then((msgs) => {
          setMessagesBySession((prev) => ({ ...prev, [activeSessionId]: msgs }));
          const lastWithArt = [...msgs].reverse().find((m) => m.artifact);
          if (lastWithArt?.artifact) {
            setActiveArtifact(lastWithArt.artifact);
          }
        })
        .catch((err) => {
          console.error('Failed to fetch messages for session:', err);
        });
    }
  }, [activeSessionId, messagesBySession]);

  // Current session messages
  const currentMessages = activeSessionId ? messagesBySession[activeSessionId] || [] : [];

  // Handlers
  const handleSelectSession = async (sessionId: string) => {
    setActiveSessionId(sessionId);
    setErrorState({ hasError: false, type: 'none', title: '', message: '' });

    try {
      const msgs = await apiFetchMessages(sessionId);
      setMessagesBySession((prev) => ({ ...prev, [sessionId]: msgs }));
      const lastMsgWithArtifact = [...msgs].reverse().find((m) => m.artifact);
      if (lastMsgWithArtifact?.artifact) {
        setActiveArtifact(lastMsgWithArtifact.artifact);
        setIsArtifactOpen(true);
      } else {
        setActiveArtifact(null);
        setIsArtifactOpen(false);
      }
    } catch (err) {
      console.error('Failed to load session messages:', err);
    }
  };

  const handleNewChat = async () => {
    try {
      const newSession = await apiCreateSession('New Growth Chat');
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(newSession.id);
      setMessagesBySession((prev) => ({ ...prev, [newSession.id]: [] }));
      setActiveArtifact(null);
      setIsArtifactOpen(false);
      setErrorState({ hasError: false, type: 'none', title: '', message: '' });
    } catch (err: any) {
      console.error('Failed to create new chat session:', err);
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    try {
      await apiDeleteSession(sessionId);
      const updatedSessions = sessions.filter((s) => s.id !== sessionId);
      setSessions(updatedSessions);

      const updatedMessages = { ...messagesBySession };
      delete updatedMessages[sessionId];
      setMessagesBySession(updatedMessages);

      if (activeSessionId === sessionId) {
        if (updatedSessions.length > 0) {
          handleSelectSession(updatedSessions[0].id);
        } else {
          handleNewChat();
        }
      }
    } catch (err) {
      console.error('Failed to delete session:', err);
    }
  };

  const handleSelectModel = (provider: ModelProvider) => {
    setSelectedModel(provider);
    setErrorState({ hasError: false, type: 'none', title: '', message: '' });
  };

  const handleOpenArtifact = (artifact: Artifact) => {
    setActiveArtifact(artifact);
    setIsArtifactOpen(true);
  };

  const handleToggleArtifact = () => {
    setIsArtifactOpen(!isArtifactOpen);
  };

  const handleDismissError = () => {
    setErrorState({ hasError: false, type: 'none', title: '', message: '' });
  };

  // Real Message Sending via FastAPI / Express backend
  const handleSendMessage = async (content: string, skillHint?: 'qa' | 'ship30' | 'artifact') => {
    if (!activeSessionId || !content.trim()) return;

    const tempUserMsgId = `msg-user-temp-${Date.now()}`;
    const userMessage: Message = {
      id: tempUserMsgId,
      session_id: activeSessionId,
      role: 'user',
      content: content.trim(),
      created_at: new Date().toISOString(),
    };

    // Optimistically append user message to current session
    const optimisticMessages = [...currentMessages, userMessage];
    setMessagesBySession((prev) => ({
      ...prev,
      [activeSessionId]: optimisticMessages,
    }));

    // Stage 1: Searching transcripts
    setLoadingStage({
      isLoading: true,
      stage: 'searching',
      statusText: 'Searching Lenny’s podcast transcripts (pgvector cosine similarity)...',
    });

    try {
      // Simulate stage transition for clear visual feedback
      const evalTimer = setTimeout(() => {
        setLoadingStage({
          isLoading: true,
          stage: 'evaluating',
          statusText: 'Evaluating evidence sufficiency & relevance threshold...',
        });
      }, 400);

      const asstMessage = await apiSendMessage(activeSessionId, {
        content: content.trim(),
        provider: selectedModel,
        skill_hint: skillHint,
        history: (currentMessages || [])
          .filter((m) => m.role === 'user' || m.role === 'assistant')
          .slice(-10)
          .map((m) => ({ role: m.role as 'user' | 'assistant', content: m.content })),
      });

      clearTimeout(evalTimer);

      // Append real assistant message
      const finalizedMessages = [...optimisticMessages, asstMessage];
      setMessagesBySession((prev) => ({
        ...prev,
        [activeSessionId]: finalizedMessages,
      }));

      // Open artifact if returned
      if (asstMessage.artifact) {
        setActiveArtifact(asstMessage.artifact);
        setIsArtifactOpen(true);
      }

      // Refresh session list to update title, preview text, and counts
      const updatedSessions = await apiFetchSessions();
      setSessions(updatedSessions);
    } catch (err: any) {
      console.error('Error sending message:', err);
      const errMsg = err.message || 'An unexpected error occurred while processing your request.';

      if (errMsg.toLowerCase().includes('ollama') || errMsg.toLowerCase().includes('11434')) {
        setErrorState({
          hasError: true,
          type: 'ollama_unavailable',
          title: 'Ollama Service Notice',
          message: errMsg,
          actionLabel: 'Switch to Gemini Cloud',
          actionProvider: 'gemini',
        });
      } else if (errMsg.toLowerCase().includes('gemini') || errMsg.toLowerCase().includes('api_key')) {
        setErrorState({
          hasError: true,
          type: 'gemini_unconfigured',
          title: 'Gemini Cloud API Notice',
          message: errMsg,
          actionLabel: 'Switch to Ollama Local',
          actionProvider: 'ollama',
        });
      } else {
        setErrorState({
          hasError: true,
          type: 'generic',
          title: 'Query Processing Error',
          message: errMsg,
        });
      }
    } finally {
      setLoadingStage({ isLoading: false, stage: 'idle', statusText: '' });
    }
  };

  // State Simulator helper for evaluator testing
  const handleSimulateState = (type: 'normal' | 'loading' | 'insufficient' | 'ollama_error' | 'gemini_error') => {
    switch (type) {
      case 'normal':
        if (sessions.length > 0) handleSelectSession(sessions[0].id);
        break;
      case 'loading':
        setLoadingStage({
          isLoading: true,
          stage: 'searching',
          statusText: 'Searching Lenny’s podcast transcripts (pgvector)...',
        });
        setTimeout(() => {
          setLoadingStage({
            isLoading: true,
            stage: 'evaluating',
            statusText: 'Evaluating evidence sufficiency & ranking chunks...',
          });
        }, 1000);
        setTimeout(() => {
          setLoadingStage({
            isLoading: true,
            stage: 'artifact',
            statusText: 'Generating Ship 30 for 30 essay artifact...',
          });
        }, 2000);
        setTimeout(() => {
          setLoadingStage({ isLoading: false, stage: 'idle', statusText: '' });
        }, 3000);
        break;
      case 'insufficient':
        handleSendMessage('What are the best strategies for residential commercial real estate tax loopholes?');
        break;
      case 'ollama_error':
        setErrorState({
          hasError: true,
          type: 'ollama_unavailable',
          title: 'Ollama Provider Unavailable',
          message: 'Unable to reach local Ollama daemon at http://localhost:11434. Please ensure Ollama is running or switch to cloud Gemini.',
          actionLabel: 'Switch to Gemini Cloud',
          actionProvider: 'gemini',
        });
        break;
      case 'gemini_error':
        setErrorState({
          hasError: true,
          type: 'gemini_unconfigured',
          title: 'Gemini Cloud API Key Missing',
          message: 'GEMINI_API_KEY environment variable is not configured. Please supply an API key or use local Ollama.',
          actionLabel: 'Switch to Ollama Local',
          actionProvider: 'ollama',
        });
        break;
    }
  };

  return (
    <div
      id="app-root-shell"
      className="h-screen w-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden font-sans"
    >
      {/* 1. Header */}
      <Header
        selectedModel={selectedModel}
        modelOptions={modelOptions}
        onSelectModel={handleSelectModel}
        isArtifactOpen={isArtifactOpen}
        onToggleArtifact={handleToggleArtifact}
        hasActiveArtifact={Boolean(activeArtifact)}
        onToggleMobileSidebar={() => setIsMobileSidebarOpen(true)}
        errorState={errorState}
        onSimulateState={handleSimulateState}
      />

      {/* 2. Main Workspace Layout */}
      <div className="flex-1 flex overflow-hidden relative">
        {/* Session Sidebar (Left Region) */}
        <SessionSidebar
          sessions={sessions}
          activeSessionId={activeSessionId}
          onSelectSession={handleSelectSession}
          onNewChat={handleNewChat}
          onDeleteSession={handleDeleteSession}
          isMobileOpen={isMobileSidebarOpen}
          onCloseMobile={() => setIsMobileSidebarOpen(false)}
        />

        {/* Central Chat & Composer (Middle Region) */}
        <div className="flex-1 flex flex-col min-w-0 bg-slate-950 overflow-hidden relative">
          <ChatArea
            messages={currentMessages}
            isLoading={loadingStage.isLoading}
            loadingStage={loadingStage}
            errorState={errorState}
            onDismissError={handleDismissError}
            onSwitchProvider={handleSelectModel}
            onSelectPrompt={(prompt) => handleSendMessage(prompt)}
            onOpenArtifact={handleOpenArtifact}
            promptExamples={MOCK_PROMPT_EXAMPLES}
          />

          <MessageComposer
            onSendMessage={handleSendMessage}
            isLoading={loadingStage.isLoading}
            selectedModel={selectedModel}
          />
        </div>

        {/* Artifact Viewer (Right Region) */}
        <ArtifactViewer
          artifact={activeArtifact}
          isOpen={isArtifactOpen}
          onClose={() => setIsArtifactOpen(false)}
        />
      </div>
    </div>
  );
}
