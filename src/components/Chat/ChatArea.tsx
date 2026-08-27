import React, { useRef, useEffect } from 'react';
import { Message, Artifact, PromptExample, LoadingStageInfo, UIErrorState, ModelProvider } from '../../types';
import { EmptyState } from './EmptyState';
import { MessageItem } from './MessageItem';
import { LoadingState } from './LoadingState';
import { ErrorBanner } from './ErrorBanner';

interface ChatAreaProps {
  messages: Message[];
  isLoading: boolean;
  loadingStage: LoadingStageInfo;
  errorState: UIErrorState;
  onDismissError: () => void;
  onSwitchProvider: (provider: ModelProvider) => void;
  onSelectPrompt: (promptText: string) => void;
  onOpenArtifact: (artifact: Artifact) => void;
  promptExamples: PromptExample[];
}

export const ChatArea: React.FC<ChatAreaProps> = ({
  messages,
  isLoading,
  loadingStage,
  errorState,
  onDismissError,
  onSwitchProvider,
  onSelectPrompt,
  onOpenArtifact,
  promptExamples,
}) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading, loadingStage]);

  return (
    <main
      id="chat-area"
      className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8 flex flex-col justify-between"
      aria-label="Chat Conversation Stream"
    >
      <div className="max-w-4xl mx-auto w-full">
        {/* Error Notification Banner if active */}
        {errorState.hasError && (
          <div className="mb-4">
            <ErrorBanner
              errorState={errorState}
              onDismiss={onDismissError}
              onSwitchProvider={onSwitchProvider}
            />
          </div>
        )}

        {/* Empty State vs Message Stream */}
        {messages.length === 0 ? (
          <EmptyState
            examples={promptExamples}
            onSelectPrompt={onSelectPrompt}
          />
        ) : (
          <div className="space-y-4">
            {messages.map((message) => (
              <MessageItem
                key={message.id}
                message={message}
                onOpenArtifact={onOpenArtifact}
              />
            ))}

            {/* Loading Indicator */}
            {isLoading && (
              <div className="pt-2">
                <LoadingState stageInfo={loadingStage} />
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        )}
      </div>
    </main>
  );
};
