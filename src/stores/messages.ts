import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { invoke } from "@tauri-apps/api/core"
import { toast } from "vue-sonner"
import type { Message } from "@/types/models"

export const useMessageStore = defineStore("messages", () => {
  const messages = ref<Message[]>([])
  const loading = ref(false)
  const streamingMessageId = ref<string | null>(null)

  /** The personality ID currently streaming a response (null if idle). */
  const streamingPersonalityId = computed(() => {
    if (!streamingMessageId.value) return null
    const msg = messages.value.find(m => m.id === streamingMessageId.value)
    return msg?.personality_id ?? null
  })

  // --- Actions ---

  async function fetchForConversation(conversationId: string) {
    loading.value = true
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/messages`,
      })
      messages.value = JSON.parse(response)
    } catch (err) {
      toast.error("Failed to load messages")
      console.error("fetchForConversation error:", err)
    } finally {
      loading.value = false
    }
  }

  async function addUserMessage(conversationId: string, content: string): Promise<Message | null> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/messages`,
        body: JSON.stringify({ role: "user", content }),
      })
      const created = JSON.parse(response) as Message
      messages.value.push(created)
      return created
    } catch (err) {
      toast.error("Failed to send message")
      console.error("addUserMessage error:", err)
      return null
    }
  }

  async function addAssistantMessage(
    conversationId: string,
    personalityId: string,
    content: string,
  ): Promise<Message | null> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/messages`,
        body: JSON.stringify({ role: "assistant", personality_id: personalityId, content }),
      })
      const created = JSON.parse(response) as Message
      // Don't push to local array — caller uses finalizeMessage to replace the streaming placeholder
      return created
    } catch (err) {
      toast.error("Failed to save assistant message")
      console.error("addAssistantMessage error:", err)
      return null
    }
  }

  /** Create a local placeholder message for streaming (not saved to backend yet). */
  function createStreamingPlaceholder(conversationId: string, personalityId: string): string {
    const placeholderId = `streaming-${Date.now()}`
    const placeholder: Message = {
      id: placeholderId,
      conversation_id: conversationId,
      role: "assistant",
      personality_id: personalityId,
      content: "",
      created_at: new Date().toISOString(),
    }
    messages.value.push(placeholder)
    streamingMessageId.value = placeholderId
    return placeholderId
  }

  /** Append a token to the currently streaming message. */
  function appendStreamingToken(messageId: string, token: string) {
    const msg = messages.value.find(m => m.id === messageId)
    if (msg) {
      msg.content += token
    }
  }

  /** Finalize a streaming message: replace placeholder with real saved message. */
  function finalizeMessage(messageId: string, savedMessage: Message) {
    const idx = messages.value.findIndex(m => m.id === messageId)
    if (idx !== -1) {
      messages.value[idx] = savedMessage
    }
    if (streamingMessageId.value === messageId) {
      streamingMessageId.value = null
    }
  }

  /** Clear streaming state without finalizing (e.g., on error or abort). */
  function clearStreaming() {
    streamingMessageId.value = null
  }

  /** Clear all messages (e.g., when switching conversations). */
  function clear() {
    messages.value = []
    streamingMessageId.value = null
  }

  return {
    messages,
    loading,
    streamingMessageId,
    streamingPersonalityId,
    fetchForConversation,
    addUserMessage,
    addAssistantMessage,
    createStreamingPlaceholder,
    appendStreamingToken,
    finalizeMessage,
    clearStreaming,
    clear,
  }
})
