import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { invoke } from "@tauri-apps/api/core"
import { toast } from "vue-sonner"
import type { Message } from "@/types/models"

export const useMessageStore = defineStore("messages", () => {
  const messages = ref<Message[]>([])
  const loading = ref(false)

  /** Set by command palette navigation; consumed by ChatPanel to scroll + highlight. */
  const scrollToMessageId = ref<string | null>(null)

  /** Incremented by App.vue keyboard shortcut / command palette; watched by ChatPanel to trigger export. */
  const exportTrigger = ref(0)

  /** Multi-stream: maps personalityId -> placeholderId for concurrent streams. */
  const streamingMessageIds = ref<Map<string, string>>(new Map())

  /** Backward-compatible: returns the first streaming placeholder ID (or null). */
  const streamingMessageId = computed<string | null>(() => {
    const iter = streamingMessageIds.value.values().next()
    return iter.done ? null : iter.value
  })

  /** All personality IDs that are currently streaming. */
  const streamingPersonalityIds = computed<Set<string>>(() => {
    return new Set(streamingMessageIds.value.keys())
  })

  /** Backward-compatible: returns first streaming personality ID (or null). */
  const streamingPersonalityId = computed(() => {
    const iter = streamingMessageIds.value.keys().next()
    return iter.done ? null : iter.value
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
      // Don't push to local array -- caller uses finalizeMessage to replace the streaming placeholder
      return created
    } catch (err) {
      toast.error("Failed to save assistant message")
      console.error("addAssistantMessage error:", err)
      return null
    }
  }

  /** Create a local placeholder message for streaming (not saved to backend yet). */
  function createStreamingPlaceholder(conversationId: string, personalityId: string): string {
    const placeholderId = `streaming-${personalityId}-${Date.now()}`
    const placeholder: Message = {
      id: placeholderId,
      conversation_id: conversationId,
      role: "assistant",
      personality_id: personalityId,
      content: "",
      created_at: new Date().toISOString(),
    }
    messages.value.push(placeholder)
    // Register in multi-stream map
    const newMap = new Map(streamingMessageIds.value)
    newMap.set(personalityId, placeholderId)
    streamingMessageIds.value = newMap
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
    // Remove from multi-stream map
    const newMap = new Map(streamingMessageIds.value)
    for (const [pid, mid] of newMap) {
      if (mid === messageId) {
        newMap.delete(pid)
      }
    }
    streamingMessageIds.value = newMap
  }

  /** Get the streaming placeholder ID for a specific personality. */
  function getStreamingPlaceholderId(personalityId: string): string | null {
    return streamingMessageIds.value.get(personalityId) ?? null
  }

  /** Remove a message by ID (e.g., error placeholders). */
  function removeMessage(messageId: string) {
    const idx = messages.value.findIndex(m => m.id === messageId)
    if (idx !== -1) {
      messages.value.splice(idx, 1)
    }
    // Also clean from streaming map if present
    const newMap = new Map(streamingMessageIds.value)
    for (const [pid, mid] of newMap) {
      if (mid === messageId) {
        newMap.delete(pid)
      }
    }
    if (newMap.size !== streamingMessageIds.value.size) {
      streamingMessageIds.value = newMap
    }
  }

  /** Clear streaming state without finalizing (e.g., on error or abort). */
  function clearStreaming() {
    streamingMessageIds.value = new Map()
  }

  /** Update the content of an existing message on the backend and locally. */
  async function updateMessage(
    conversationId: string,
    messageId: string,
    content: string,
  ): Promise<Message | null> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/messages/${messageId}`,
        method: "PATCH",
        body: JSON.stringify({ content }),
      })
      const updated = JSON.parse(response) as Message
      const idx = messages.value.findIndex(m => m.id === messageId)
      if (idx !== -1) {
        messages.value[idx] = updated
      }
      return updated
    } catch (err) {
      toast.error("Failed to update message")
      console.error("updateMessage error:", err)
      return null
    }
  }

  /** Delete all messages after a given timestamp in a conversation. */
  async function deleteMessagesAfter(
    conversationId: string,
    afterTimestamp: string,
  ): Promise<void> {
    try {
      await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/messages?after=${encodeURIComponent(afterTimestamp)}`,
        method: "DELETE",
      })
      // Remove matching messages from local array
      messages.value = messages.value.filter(
        m => m.created_at <= afterTimestamp,
      )
    } catch (err) {
      toast.error("Failed to delete messages")
      console.error("deleteMessagesAfter error:", err)
    }
  }

  /** Clear all messages (e.g., when switching conversations). */
  function clear() {
    messages.value = []
    streamingMessageIds.value = new Map()
  }

  return {
    messages,
    loading,
    scrollToMessageId,
    exportTrigger,
    streamingMessageIds,
    streamingMessageId,
    streamingPersonalityIds,
    streamingPersonalityId,
    fetchForConversation,
    addUserMessage,
    addAssistantMessage,
    createStreamingPlaceholder,
    appendStreamingToken,
    finalizeMessage,
    getStreamingPlaceholderId,
    removeMessage,
    updateMessage,
    deleteMessagesAfter,
    clearStreaming,
    clear,
  }
})
