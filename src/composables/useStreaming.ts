import { ref, computed } from "vue"
import { fetchEventSource } from "@microsoft/fetch-event-source"
import type { OrchestrateEvent } from "@/types/models"

const STREAM_URL = "http://127.0.0.1:8008/api/chat/stream"
const ORCHESTRATE_URL = "http://127.0.0.1:8008/api/chat/orchestrate"

export interface StreamPayload {
  conversation_id: string
  message_content: string
  personality_id: string
  provider: string
  model: string
  system_prompt: string
  api_key: string
  history: Array<{ role: string; content: string }>
}

export interface PersonalityPayload {
  id: string
  name: string
  provider: string
  model: string
  system_prompt_raw: string
  relevancy: number
  talkativeness: number
  token_limit: number | null
  message_limit: number | null
}

export interface OrchestratePayload {
  conversation_id: string
  message_content: string
  personalities: PersonalityPayload[]
  mentioned_ids: string[]
  history: Array<{ role: string; content: string }>
  api_keys: Record<string, string>
  relevance_model?: string
  relevance_provider?: string
  relevance_api_key?: string
  max_inter_replies?: number
}

export function useStreaming() {
  const isSingleStreaming = ref(false)
  const isOrchestrationStreaming = ref(false)
  let singleController: AbortController | null = null
  let orchestrationController: AbortController | null = null

  /** True when either single-stream or orchestration is active. */
  const isStreaming = computed(() => isSingleStreaming.value || isOrchestrationStreaming.value)

  async function streamChat(
    payload: StreamPayload,
    onDelta: (token: string) => void,
    onDone: () => void,
    onError: (error: Error) => void,
  ) {
    singleController = new AbortController()
    isSingleStreaming.value = true
    let doneHandled = false

    function handleDone() {
      if (doneHandled) return
      doneHandled = true
      isSingleStreaming.value = false
      onDone()
    }

    try {
      await fetchEventSource(STREAM_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: singleController.signal,
        openWhenHidden: true,

        onmessage(event) {
          if (event.data === "[DONE]") {
            handleDone()
            return
          }
          try {
            const parsed = JSON.parse(event.data) as {
              type?: string
              text?: string
              token?: string
              message?: string
            }
            if (parsed.type === "done") {
              handleDone()
              return
            }
            if (parsed.type === "error") {
              isSingleStreaming.value = false
              onError(new Error(parsed.message ?? "Stream error"))
              return
            }
            const delta = parsed.text ?? parsed.token
            if (delta) {
              onDelta(delta)
            }
          } catch {
            onDelta(event.data)
          }
        },

        onclose() {
          handleDone()
        },

        onerror(err) {
          isSingleStreaming.value = false
          if (singleController?.signal.aborted) return
          onError(err instanceof Error ? err : new Error(String(err)))
          throw err
        },
      })
    } catch (err) {
      if (singleController?.signal.aborted) {
        isSingleStreaming.value = false
        return
      }
      isSingleStreaming.value = false
      onError(err instanceof Error ? err : new Error(String(err)))
    }
  }

  async function streamOrchestrate(
    payload: OrchestratePayload,
    onEvent: (event: OrchestrateEvent) => void,
    onComplete: () => void,
    onError: (error: Error) => void,
  ) {
    orchestrationController = new AbortController()
    isOrchestrationStreaming.value = true
    let completeHandled = false

    function handleComplete() {
      if (completeHandled) return
      completeHandled = true
      isOrchestrationStreaming.value = false
      onComplete()
    }

    try {
      await fetchEventSource(ORCHESTRATE_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: orchestrationController.signal,
        openWhenHidden: true,

        onmessage(event) {
          if (event.data === "[DONE]") {
            handleComplete()
            return
          }
          try {
            const parsed = JSON.parse(event.data) as OrchestrateEvent
            if (parsed.type === "all_done") {
              onEvent(parsed)
              handleComplete()
              return
            }
            onEvent(parsed)
          } catch {
            // Non-JSON event data -- ignore for orchestration
          }
        },

        onclose() {
          handleComplete()
        },

        onerror(err) {
          isOrchestrationStreaming.value = false
          if (orchestrationController?.signal.aborted) return
          onError(err instanceof Error ? err : new Error(String(err)))
          throw err
        },
      })
    } catch (err) {
      if (orchestrationController?.signal.aborted) {
        isOrchestrationStreaming.value = false
        return
      }
      isOrchestrationStreaming.value = false
      onError(err instanceof Error ? err : new Error(String(err)))
    }
  }

  function stopStreaming() {
    if (singleController) {
      singleController.abort()
      singleController = null
    }
    isSingleStreaming.value = false
  }

  function stopOrchestration() {
    if (orchestrationController) {
      orchestrationController.abort()
      orchestrationController = null
    }
    isOrchestrationStreaming.value = false
  }

  function stopAll() {
    stopStreaming()
    stopOrchestration()
  }

  return {
    isStreaming,
    isSingleStreaming,
    isOrchestrationStreaming,
    streamChat,
    streamOrchestrate,
    stopStreaming,
    stopOrchestration,
    stopAll,
  }
}
