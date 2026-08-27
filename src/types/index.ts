export type ModelProvider = 'ollama' | 'gemini';

export type SkillType = 'qa' | 'ship30' | 'artifact';

export type GroundedState = 'sufficient' | 'insufficient' | 'none';

export interface Source {
  id: string;
  episode_id: string;
  episode_title: string;
  guest: string;
  chunk_index: number;
  chunk_id: string;
  content: string;
  relevance_score: number;
  source_url?: string;
  timestamp_hint?: string;
}

export interface Artifact {
  id: string;
  session_id: string;
  message_id: string;
  type: 'markdown' | 'html';
  title: string;
  content: string;
  created_at: string;
  word_count?: number;
  is_sanitized: boolean;
  security_policy_notes?: string;
}

export interface Message {
  id: string;
  session_id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  grounded_state?: GroundedState;
  sources?: Source[];
  artifact?: Artifact;
  llm_provider?: ModelProvider;
  llm_model?: string;
  latency_ms?: number;
  skill_used?: SkillType;
}

export interface Session {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
  preview_text: string;
}

export interface ModelOption {
  provider: ModelProvider;
  model_name: string;
  display_name: string;
  type: 'local' | 'cloud';
  status: 'available' | 'unavailable' | 'checking';
  badge: string;
  description: string;
  status_message?: string;
}

export interface LoadingStageInfo {
  isLoading: boolean;
  stage: 'idle' | 'searching' | 'evaluating' | 'generating' | 'artifact';
  statusText: string;
  stepNumber?: number;
}

export interface UIErrorState {
  hasError: boolean;
  type: 'none' | 'ollama_unavailable' | 'gemini_unconfigured' | 'database_error' | 'generic';
  title: string;
  message: string;
  actionLabel?: string;
  actionProvider?: ModelProvider;
}

export interface PromptExample {
  id: string;
  category: 'Retention' | 'Growth Teams' | 'Ship 30 Essay' | 'Prioritization';
  title: string;
  prompt: string;
  skillHint?: SkillType;
}
