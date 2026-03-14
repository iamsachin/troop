/** Shared TypeScript interfaces matching backend response shapes. */

export interface Personality {
  id: string
  name: string
  avatar_color: string
  system_prompt_raw: string
  system_prompt_refined: string | null
  provider: "openai" | "anthropic"
  model: string
  talkativeness: number // 0.0=Quiet, 0.5=Balanced, 1.0=Chatty (continuous)
  relevancy: number // 0.0-1.0, controls relevance threshold (1.0 = strict, 0.0 = loose)
  token_limit: number | null // max tokens per conversation (null = unlimited)
  message_limit: number | null // max messages per conversation (null = unlimited)
  created_at: string
  updated_at: string
}

export interface Project {
  id: string
  name: string
  created_at: string
  updated_at: string
}

export interface Conversation {
  id: string
  project_id: string
  title: string
  created_at: string
  updated_at: string
}

export interface Message {
  id: string
  conversation_id: string
  role: "user" | "assistant"
  personality_id: string | null
  content: string
  created_at: string
}

export interface ProjectPersonality {
  project_id: string
  personality_id: string
  talkativeness_override: number | null
  enabled: boolean
  added_at: string
}

// --- Multi-agent orchestration types ---

export type PersonalityStatus = "idle" | "evaluating" | "streaming" | "done" | "error" | "limit_reached"

export interface PersonalityUsage {
  tokens_used: number
  messages_sent: number
  token_limit: number | null
  message_limit: number | null
}

export interface ActivityLogEntry {
  id: string
  event_type: string // "relevance_check" | "stream_start" | "stream_done" | "error" | "limit_reached"
  detail: string // JSON string
  created_at: string
}

/** SSE event from /api/chat/orchestrate */
export interface OrchestrateEvent {
  type: "relevance_result" | "stream_start" | "delta" | "done" | "error" | "limit_reached" | "all_done" | "url_previews" | "tool_use" | "tool_result" | "knowledge_truncated" | "inter_reply_start"
  personality_id?: string
  replying_to_personality_id?: string
  relevant?: boolean
  text?: string
  message?: string
  usage?: { prompt_tokens?: number; completion_tokens?: number; total_tokens?: number }
  previews?: UrlPreview[]
  tool_name?: string
  tool_input?: Record<string, unknown>
  result_preview?: string
}

/** 10-color palette for personality avatars -- good contrast with white text. */
export const AVATAR_COLORS = [
  "#ef4444", // red
  "#f97316", // orange
  "#eab308", // yellow
  "#22c55e", // green
  "#06b6d4", // cyan
  "#3b82f6", // blue
  "#6366f1", // indigo (default)
  "#8b5cf6", // violet
  "#ec4899", // pink
  "#64748b", // slate
] as const

// --- Knowledge and MCP types ---

export interface KnowledgeAttachment {
  id: string
  personality_id: string
  type: "file" | "url" | "text"
  name: string
  source_url: string | null
  content: string
  content_size: number
  last_fetched_at: string | null
  created_at: string
  updated_at: string
}

export interface McpServer {
  id: string
  personality_id: string
  name: string
  command: string
  args: string[]
  env: Record<string, string>
  enabled: boolean
  created_at: string
  updated_at: string
}

export interface ToolCallEvent {
  tool_name: string
  tool_input: Record<string, unknown>
  result_preview?: string
  status: "calling" | "done" | "error"
}

export interface UrlPreview {
  url: string
  title: string
  preview: string
  error?: boolean
}

export interface SearchResult {
  conversation_id: string
  message_id: string
  source_type: "message" | "title"
  snippet: string
  conversation_title: string
  rank: number
}

/** Talkativeness levels: 5-point scale */
export const TALKATIVENESS_LEVELS = [
  { value: 0, label: "Minimal" },
  { value: 0.25, label: "Quiet" },
  { value: 0.5, label: "Balanced" },
  { value: 0.75, label: "Chatty" },
  { value: 1, label: "Verbose" },
] as const

/** Relevancy levels: 5-point scale (higher = stricter filtering) */
export const RELEVANCY_LEVELS = [
  { value: 0, label: "Any" },
  { value: 0.25, label: "Low" },
  { value: 0.5, label: "Medium" },
  { value: 0.75, label: "High" },
  { value: 1, label: "Strict" },
] as const
