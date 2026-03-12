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
  added_at: string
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

/** Talkativeness levels: 0=Quiet, 1=Balanced, 2=Chatty */
export const TALKATIVENESS_LEVELS = [
  { value: 0, label: "Quiet" },
  { value: 0.5, label: "Balanced" },
  { value: 1, label: "Chatty" },
] as const
