import { ref, onMounted, onUnmounted } from "vue"
import { useConnectionStore } from "@/stores/connection"

/** Polling interval during startup (fast) */
const STARTUP_INTERVAL = 1000
/** Maximum startup wait before giving up (30 seconds) */
const STARTUP_TIMEOUT = 30000
/** Polling interval once connected (slower) */
const CONNECTED_INTERVAL = 5000
/** Polling interval during reconnection */
const RECONNECT_INTERVAL = 2000

/**
 * Manages backend sidecar lifecycle and health polling.
 *
 * On mount: calls invoke('start_backend') then polls health.
 * Startup: polls every 1s for up to 30s.
 * Connected: polls every 5s.
 * Reconnecting: polls every 2s.
 */
export function useBackendHealth() {
  const connectionStore = useConnectionStore()
  const pollInterval = ref(STARTUP_INTERVAL)
  let timeoutId: ReturnType<typeof setTimeout> | null = null
  let stopped = false
  let startupStartTime = 0

  async function invokeCommand<T>(command: string, args?: Record<string, unknown>): Promise<T> {
    const { invoke } = await import("@tauri-apps/api/core")
    return invoke<T>(command, args)
  }

  async function startBackend(): Promise<void> {
    try {
      await invokeCommand("start_backend")
    } catch (err) {
      console.error("Failed to start backend:", err)
    }
  }

  async function checkHealth(): Promise<boolean> {
    try {
      const result = await invokeCommand<string>("check_backend_health")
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
      pollInterval.value = CONNECTED_INTERVAL
    } else {
      if (connectionStore.isConnected) {
        // Was connected, lost connection -> reconnecting
        connectionStore.setDisconnected()
        pollInterval.value = RECONNECT_INTERVAL
      } else if (connectionStore.isLoading) {
        // Still in startup phase
        const elapsed = Date.now() - startupStartTime
        if (elapsed > STARTUP_TIMEOUT) {
          connectionStore.setError("Backend failed to start within 30 seconds")
          return
        }
        pollInterval.value = STARTUP_INTERVAL
      }
    }

    if (!stopped) {
      timeoutId = setTimeout(poll, pollInterval.value)
    }
  }

  async function start() {
    stopped = false
    startupStartTime = Date.now()
    connectionStore.setLoading()

    // Start the sidecar first, then begin polling
    await startBackend()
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
