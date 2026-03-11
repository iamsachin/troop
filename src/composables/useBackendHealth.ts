import { ref, onMounted, onUnmounted } from "vue"
import { useConnectionStore } from "@/stores/connection"

const INITIAL_INTERVAL = 1000
const MAX_INTERVAL = 10000
const BACKOFF_FACTOR = 2

/**
 * Polls the backend health endpoint via Tauri invoke.
 * Uses exponential backoff on failure (1s, 2s, 4s, max 10s).
 * Updates the connection store with status.
 */
export function useBackendHealth() {
  const connectionStore = useConnectionStore()
  const pollInterval = ref(INITIAL_INTERVAL)
  let timeoutId: ReturnType<typeof setTimeout> | null = null
  let stopped = false

  async function checkHealth(): Promise<boolean> {
    try {
      // Dynamic import to avoid breaking in test/non-Tauri environments
      const { invoke } = await import("@tauri-apps/api/core")
      const result = await invoke<string>("check_backend_health")
      return result === "ok"
    } catch {
      return false
    }
  }

  async function poll() {
    if (stopped) return

    const healthy = await checkHealth()

    if (healthy) {
      connectionStore.setConnected()
      pollInterval.value = INITIAL_INTERVAL
    } else {
      if (connectionStore.isConnected) {
        connectionStore.setDisconnected()
      }
      // Exponential backoff on failure
      pollInterval.value = Math.min(
        pollInterval.value * BACKOFF_FACTOR,
        MAX_INTERVAL,
      )
    }

    if (!stopped) {
      timeoutId = setTimeout(poll, pollInterval.value)
    }
  }

  function start() {
    stopped = false
    connectionStore.setLoading()
    poll()
  }

  function stop() {
    stopped = true
    if (timeoutId) {
      clearTimeout(timeoutId)
      timeoutId = null
    }
  }

  onMounted(() => {
    start()
  })

  onUnmounted(() => {
    stop()
  })

  return {
    checkHealth,
    start,
    stop,
  }
}
