import { Session, Message, ModelOption, Source, Artifact, ModelProvider, SkillType } from '../types';

export interface SendMessagePayload {
  content: string;
  provider?: ModelProvider;
  skill_hint?: SkillType;
  guest_filter?: string;
  history?: Array<{ role: 'user' | 'assistant'; content: string }>;
}

export interface BackendMessageResponse {
  id: string;
  message_id: string;
  session_id: string;
  role: 'user' | 'assistant';
  content: string;
  sources: Array<{
    document_id: string;
    episode_id?: string;
    episode_title?: string;
    guest?: string;
    chunk_index?: number;
    chunk_id?: string;
    content?: string;
    relevance?: number;
    relevance_score?: number;
    source_url?: string;
    similarity_score?: number;
  }>;
  route: string;
  model?: string;
  artifact_type?: 'markdown' | 'html' | null;
  grounded: boolean;
  latency_ms: number;
  metadata?: Record<string, any>;
  created_at?: string;
}

function mapBackendMessageToFrontend(m: BackendMessageResponse): Message {
  const sources: Source[] = (m.sources || []).map((s, idx) => ({
    id: s.chunk_id || `src-${idx}`,
    episode_id: s.episode_id || s.document_id || 'ep-unknown',
    episode_title: s.episode_title || 'Lenny’s Podcast Episode',
    guest: s.guest || 'Lenny’s Guest',
    chunk_index: s.chunk_index ?? idx,
    chunk_id: s.chunk_id || `chunk-${idx}`,
    content: s.content || '',
    relevance_score: s.relevance ?? s.relevance_score ?? s.similarity_score ?? 0.85,
    source_url: s.source_url || 'https://www.lennysnewsletter.com/podcast',
  }));

  let artifact: Artifact | undefined = undefined;
  if (m.artifact_type && m.content) {
    const isHtml = m.artifact_type === 'html' || m.content.includes('<!DOCTYPE html>') || m.content.includes('<html');
    artifact = {
      id: `art-${m.id || m.message_id}`,
      session_id: m.session_id,
      message_id: m.id || m.message_id,
      type: isHtml ? 'html' : 'markdown',
      title: isHtml ? 'Interactive Growth Matrix' : 'Ship 30 for 30 Growth Essay',
      content: m.content,
      created_at: m.created_at || new Date().toISOString(),
      word_count: m.content.split(/\s+/).length,
      is_sanitized: true,
    };
  }

  return {
    id: m.id || m.message_id,
    session_id: m.session_id,
    role: m.role,
    content: m.content,
    created_at: m.created_at || new Date().toISOString(),
    grounded_state: m.grounded ? (sources.length > 0 ? 'sufficient' : 'none') : 'insufficient',
    sources: sources.length > 0 ? sources : undefined,
    artifact,
    llm_provider: (m.model?.includes('gemini') ? 'gemini' : 'ollama') as ModelProvider,
    llm_model: m.model,
    latency_ms: m.latency_ms,
    skill_used: (m.route as SkillType) || 'qa',
  };
}

export async function apiFetchSessions(): Promise<Session[]> {
  const res = await fetch('/api/sessions');
  if (!res.ok) {
    throw new Error(`Failed to fetch sessions: ${res.statusText}`);
  }
  const data = await res.json();
  return (data.sessions || []).map((s: any) => ({
    id: s.session_id || s.id,
    title: s.title || 'New Growth Chat',
    created_at: s.created_at || new Date().toISOString(),
    updated_at: s.updated_at || new Date().toISOString(),
    message_count: s.message_count ?? 0,
    preview_text: s.preview_text || '',
  }));
}

export async function apiCreateSession(title: string = 'New Growth Chat'): Promise<Session> {
  const res = await fetch('/api/sessions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title }),
  });
  if (!res.ok) {
    throw new Error(`Failed to create session: ${res.statusText}`);
  }
  const s = await res.json();
  return {
    id: s.session_id || s.id,
    title: s.title || 'New Growth Chat',
    created_at: s.created_at || new Date().toISOString(),
    updated_at: s.updated_at || new Date().toISOString(),
    message_count: s.message_count ?? 0,
    preview_text: s.preview_text || '',
  };
}

export async function apiDeleteSession(sessionId: string): Promise<boolean> {
  const res = await fetch(`/api/sessions/${sessionId}`, {
    method: 'DELETE',
  });
  return res.ok;
}

export async function apiFetchMessages(sessionId: string): Promise<Message[]> {
  const res = await fetch(`/api/sessions/${sessionId}/messages`);
  if (!res.ok) {
    throw new Error(`Failed to fetch messages: ${res.statusText}`);
  }
  const data = await res.json();
  return (data.messages || []).map(mapBackendMessageToFrontend);
}

export async function apiSendMessage(
  sessionId: string,
  payload: SendMessagePayload
): Promise<Message> {
  const res = await fetch(`/api/sessions/${sessionId}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.message || errorData.error || `Error sending message (${res.status})`);
  }
  const data: BackendMessageResponse = await res.json();
  return mapBackendMessageToFrontend(data);
}

export async function apiFetchModels(): Promise<ModelOption[]> {
  const res = await fetch('/api/models');
  if (!res.ok) {
    return [];
  }
  const data = await res.json();
  return data.models || [];
}

export async function apiFetchSessionArtifacts(sessionId: string): Promise<Artifact[]> {
  const res = await fetch(`/api/sessions/${sessionId}/artifacts`);
  if (!res.ok) {
    return [];
  }
  const data = await res.json();
  return (data.artifacts || []).map((a: any) => ({
    id: a.artifact_id || a.id,
    session_id: a.session_id,
    message_id: a.message_id,
    type: (a.type?.includes('html') ? 'html' : 'markdown') as 'html' | 'markdown',
    title: a.title || (a.type?.includes('html') ? 'HTML Artifact' : 'Ship 30 Essay'),
    content: a.content || '',
    created_at: a.created_at || new Date().toISOString(),
    word_count: (a.content || '').split(/\s+/).length,
    is_sanitized: true,
  }));
}

export async function apiFetchArtifact(artifactId: string): Promise<Artifact | null> {
  const res = await fetch(`/api/artifacts/${artifactId}`);
  if (!res.ok) {
    return null;
  }
  const a = await res.json();
  return {
    id: a.artifact_id || a.id,
    session_id: a.session_id,
    message_id: a.message_id,
    type: (a.type?.includes('html') ? 'html' : 'markdown') as 'html' | 'markdown',
    title: a.title || (a.type?.includes('html') ? 'HTML Artifact' : 'Ship 30 Essay'),
    content: a.content || '',
    created_at: a.created_at || new Date().toISOString(),
    word_count: (a.content || '').split(/\s+/).length,
    is_sanitized: true,
  };
}

