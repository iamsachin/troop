import { ref, type Ref } from "vue"
import { useOrchestrationStore } from "@/stores/orchestration"
import { useMessageStore } from "@/stores/messages"
import { useStreaming, type OrchestratePayload, type PersonalityPayload } from "@/composables/useStreaming"
import { useAutoScroll } from "@/composables/useAutoScroll"
import { getKey, type Provider } from "@/composables/useApiKeys"
import type { Personality, OrchestrateEvent, ActivityLogEntry, ToolCallEvent, UrlPreview } from "@/types/models"
import { invoke } from "@tauri-apps/api/core"

/**
 * High-level orchestration flow composable.
 * Sits between ChatPanel and the backend orchestrate endpoint.
 * Manages: send message -> relevance -> multi-stream -> finalize.
 */
export function useOrchestration(
  scrollContainerRef: Ref<HTMLElement | null>,
) {
  const orchestrationStore = useOrchestrationStore()
  const messageStore = useMessageStore()
  const { streamOrchestrate, stopOrchestration, isOrchestrationStreaming } = useStreaming()
  const { autoScroll } = useAutoScroll(scrollContainerRef)

  /** Accumulated content per personality for saving on finalize. */
  const accumulatedContent = ref<Map<string, string>>(new Map())

  /** URL previews keyed by user message ID. */
  const urlPreviews = ref<Map<string, UrlPreview[]>>(new Map())

  /** Tool calls keyed by assistant message ID (personality streaming placeholder). */
  const toolCalls = ref<Map<string, ToolCallEvent[]>>(new Map())

  /** Current user message ID (for associating URL previews). */
  let currentUserMessageId: string | null = null

  /** Current conversation ID being orchestrated (set during orchestrate()). */
  let currentConversationId: string | null = null

  /**
   * Build a talkativeness-aware tone guide (same logic as ChatPanel single-stream).
   */
  function buildToneGuide(talkativeness: number): string {
    if (talkativeness <= 0.25) {
      return "\n\nKeep responses very brief -- 1-2 sentences max. Be direct and concise."
    } else if (talkativeness <= 0.5) {
      return "\n\nRespond conversationally, like a colleague in a discussion. Keep answers focused -- a short paragraph at most."
    } else if (talkativeness <= 0.75) {
      return "\n\nRespond naturally and conversationally. Give thorough but readable answers."
    } else {
      return "\n\nRespond naturally and expansively. Provide detailed, comprehensive answers with examples and nuance."
    }
  }

  /**
   * Handle an SSE event from the orchestrate endpoint.
   */
  function handleEvent(event: OrchestrateEvent) {
    const pid = event.personality_id
    if (!pid && event.type !== "all_done") return

    const logEntry: ActivityLogEntry = {
      id: `log-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      event_type: event.type,
      detail: JSON.stringify(event),
      created_at: new Date().toISOString(),
    }
    if (pid) {
      orchestrationStore.addLogEntry(pid, logEntry)
    }

    switch (event.type) {
      case "relevance_result": {
        orchestrationStore.setRelevance(pid!, event.relevant ?? false)
        if (event.relevant) {
          orchestrationStore.setStatus(pid!, "streaming")
        }
        break
      }

      case "stream_start": {
        orchestrationStore.setStatus(pid!, "streaming")
        break
      }

      case "delta": {
        // Create placeholder on first delta if not exists
        let placeholderId = messageStore.getStreamingPlaceholderId(pid!)
        if (!placeholderId && currentConversationId) {
          placeholderId = messageStore.createStreamingPlaceholder(currentConversationId, pid!)
        }
        if (placeholderId && event.text) {
          messageStore.appendStreamingToken(placeholderId, event.text)
          // Accumulate content for saving
          const current = accumulatedContent.value.get(pid!) ?? ""
          accumulatedContent.value.set(pid!, current + event.text)
        }
        autoScroll()
        break
      }

      case "done": {
        const placeholderId = messageStore.getStreamingPlaceholderId(pid!)
        const content = accumulatedContent.value.get(pid!) ?? ""
        if (placeholderId && currentConversationId && content) {
          // Save to backend and finalize placeholder
          messageStore
            .addAssistantMessage(currentConversationId, pid!, content)
            .then((saved) => {
              if (saved) {
                messageStore.finalizeMessage(placeholderId!, saved)
              }
            })
        }
        if (event.usage) {
          orchestrationStore.updateUsage(pid!, event.usage)
        }
        orchestrationStore.setStatus(pid!, "done")
        break
      }

      case "error": {
        const errorMsg = event.message ?? "Unknown error"
        orchestrationStore.setError(pid!, errorMsg)
        // Create an error placeholder in chat so user sees the error inline
        if (currentConversationId) {
          const placeholderId = messageStore.getStreamingPlaceholderId(pid!)
          if (placeholderId) {
            // Update existing placeholder with error content
            messageStore.appendStreamingToken(placeholderId, `[Error: ${errorMsg}]`)
            // Remove from streaming map but keep the message visible
            messageStore.finalizeMessage(placeholderId, {
              id: placeholderId,
              conversation_id: currentConversationId,
              role: "assistant",
              personality_id: pid!,
              content: `[Error: ${errorMsg}]`,
              created_at: new Date().toISOString(),
            })
          } else {
            // Create an error message placeholder
            const errorPlaceholderId = messageStore.createStreamingPlaceholder(
              currentConversationId,
              pid!,
            )
            messageStore.appendStreamingToken(errorPlaceholderId, `[Error: ${errorMsg}]`)
            // Finalize it immediately as a local-only message
            messageStore.finalizeMessage(errorPlaceholderId, {
              id: errorPlaceholderId,
              conversation_id: currentConversationId,
              role: "assistant",
              personality_id: pid!,
              content: `[Error: ${errorMsg}]`,
              created_at: new Date().toISOString(),
            })
          }
        }
        break
      }

      case "limit_reached": {
        orchestrationStore.setStatus(pid!, "limit_reached")
        break
      }

      case "url_previews": {
        if (event.previews && currentUserMessageId) {
          urlPreviews.value = new Map(urlPreviews.value.set(currentUserMessageId, event.previews))
        }
        break
      }

      case "tool_use": {
        if (pid && event.tool_name) {
          const placeholderId = messageStore.getStreamingPlaceholderId(pid)
          const key = placeholderId ?? pid
          const existing = toolCalls.value.get(key) ?? []
          const entry: ToolCallEvent = {
            tool_name: event.tool_name,
            tool_input: event.tool_input ?? {},
            status: "calling",
          }
          existing.push(entry)
          toolCalls.value = new Map(toolCalls.value.set(key, existing))
        }
        break
      }

      case "tool_result": {
        if (pid && event.tool_name) {
          const placeholderId = messageStore.getStreamingPlaceholderId(pid)
          const key = placeholderId ?? pid
          const existing = toolCalls.value.get(key) ?? []
          const entry = existing.find(
            (e) => e.tool_name === event.tool_name && e.status === "calling",
          )
          if (entry) {
            entry.result_preview = event.result_preview ?? ""
            entry.status = "done"
            toolCalls.value = new Map(toolCalls.value.set(key, [...existing]))
          }
        }
        break
      }

      case "inter_reply_start": {
        orchestrationStore.setStatus(pid!, "streaming")
        break
      }

      case "knowledge_truncated": {
        // Could show a toast or inline warning; for now log it
        console.warn(`Knowledge truncated for personality ${pid}`)
        break
      }

      case "all_done": {
        orchestrationStore.finishOrchestration()
        break
      }
    }
  }

  /**
   * Start orchestration: send a message and have all relevant personalities respond.
   */
  async function orchestrate(
    conversationId: string,
    messageContent: string,
    personalities: Personality[],
    mentionedIds: string[] = [],
    userMessageId?: string,
  ) {
    currentConversationId = conversationId
    accumulatedContent.value = new Map()
    urlPreviews.value = new Map()
    toolCalls.value = new Map()
    currentUserMessageId = userMessageId ?? null

    // Filter out personalities that are not enabled (check for enabled field if present)
    const activePersonalities = personalities

    // Collect unique providers and get API keys
    const providers = new Set(activePersonalities.map((p) => p.provider))
    const apiKeys: Record<string, string> = {}
    for (const provider of providers) {
      const key = await getKey(provider as Provider)
      if (key) {
        apiKeys[provider] = key
      }
    }

    // Start orchestration in the store
    const personalityIds = activePersonalities.map((p) => p.id)
    orchestrationStore.startOrchestration(personalityIds)

    // Build history from message store (last 50 messages, excluding placeholders)
    const history = messageStore.messages
      .filter((m) => !m.id.startsWith("streaming-"))
      .slice(-50)
      .map((m) => ({ role: m.role, content: m.content }))

    // Build personality payloads with talkativeness-aware system prompts
    const personalityPayloads: PersonalityPayload[] = activePersonalities.map((p) => {
      const basePrompt = p.system_prompt_refined ?? p.system_prompt_raw
      const talkativeness = p.talkativeness ?? 0.5
      const toneGuide = buildToneGuide(talkativeness)
      return {
        id: p.id,
        name: p.name,
        provider: p.provider,
        model: p.model,
        system_prompt_raw: basePrompt + toneGuide,
        relevancy: p.relevancy ?? 0.5,
        talkativeness,
        token_limit: p.token_limit ?? null,
        message_limit: p.message_limit ?? null,
      }
    })

    // Load relevance model settings
    let relevanceModel: string | undefined
    let relevanceProvider: string | undefined
    let relevanceApiKey: string | undefined
    try {
      const resp = await invoke<string>("proxy_request", { path: "api/settings/relevance_checker_model" })
      relevanceModel = JSON.parse(resp).value || undefined
    } catch { /* not set */ }
    try {
      const resp = await invoke<string>("proxy_request", { path: "api/settings/relevance_checker_provider" })
      relevanceProvider = JSON.parse(resp).value || undefined
    } catch { /* not set */ }
    if (relevanceProvider) {
      const key = await getKey(relevanceProvider as Provider)
      if (key) relevanceApiKey = key
    }

    // Load max_inter_replies setting
    let maxInterReplies = 1
    try {
      const resp = await invoke<string>("proxy_request", { path: "api/settings/max_inter_replies" })
      maxInterReplies = parseInt(JSON.parse(resp).value, 10) || 1
    } catch { /* not set, use default */ }

    const payload: OrchestratePayload = {
      conversation_id: conversationId,
      message_content: messageContent,
      personalities: personalityPayloads,
      mentioned_ids: mentionedIds,
      history,
      api_keys: apiKeys,
      relevance_model: relevanceModel,
      relevance_provider: relevanceProvider,
      relevance_api_key: relevanceApiKey,
      max_inter_replies: maxInterReplies,
    }

    await streamOrchestrate(
      payload,
      handleEvent,
      () => {
        // onComplete -- orchestration stream finished
        orchestrationStore.finishOrchestration()
      },
      (error: Error) => {
        // onError -- global stream error
        console.error("Orchestration stream error:", error)
        orchestrationStore.finishOrchestration()
      },
    )
  }

  /**
   * Stop all active orchestration streams and clean up.
   */
  function stopAll() {
    stopOrchestration()
    // Clean up all streaming placeholders
    for (const [pid] of messageStore.streamingMessageIds) {
      const placeholderId = messageStore.getStreamingPlaceholderId(pid)
      if (placeholderId) {
        messageStore.removeMessage(placeholderId)
      }
    }
    messageStore.clearStreaming()
    orchestrationStore.finishOrchestration()
    accumulatedContent.value = new Map()
    currentConversationId = null
    currentUserMessageId = null
  }

  return {
    orchestrate,
    stopAll,
    isOrchestrating: isOrchestrationStreaming,
    urlPreviews,
    toolCalls,
  }
}
