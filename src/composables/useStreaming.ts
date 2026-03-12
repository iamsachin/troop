import { ref } from "vue"
import { fetchEventSource } from "@microsoft/fetch-event-source"

const STREAM_URL = "http://127.0.0.1:8008/api/chat/stream"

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

export function useStreaming() {
  const isStreaming = ref(false)
  let controller: AbortController | null = null

  async function streamChat(
    payload: StreamPayload,
    onDelta: (token: string) => void,
    onDone: () => void,
    onError: (error: Error) => void,
  ) {
    // Create a new AbortController for each stream (supports concurrent streams)
    controller = new AbortController()
    isStreaming.value = true
    let doneHandled = false

    function handleDone() {
      if (doneHandled) return
      doneHandled = true
      isStreaming.value = false
      onDone()
    }

    try {
      await fetchEventSource(STREAM_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: controller.signal,
        openWhenHidden: true, // keep streaming when tab is not focused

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
              isStreaming.value = false
              onError(new Error(parsed.message ?? "Stream error"))
              return
            }
            // Support both {text} (backend SSE) and {token} (legacy) field names
            const delta = parsed.text ?? parsed.token
            if (delta) {
              onDelta(delta)
            }
          } catch {
            // Non-JSON event data, treat as raw token
            onDelta(event.data)
          }
        },

        onclose() {
          handleDone()
        },

        onerror(err) {
          isStreaming.value = false
          // If aborted by user, don't treat as error
          if (controller?.signal.aborted) return
          onError(err instanceof Error ? err : new Error(String(err)))
          // Returning throws prevents retry
          throw err
        },
      })
    } catch (err) {
      // fetchEventSource throws on abort -- that's expected
      if (controller?.signal.aborted) {
        isStreaming.value = false
        return
      }
      isStreaming.value = false
      onError(err instanceof Error ? err : new Error(String(err)))
    }
  }

  function stopStreaming() {
    if (controller) {
      controller.abort()
      controller = null
    }
    isStreaming.value = false
  }

  return { isStreaming, streamChat, stopStreaming }
}
