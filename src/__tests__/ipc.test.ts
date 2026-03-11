import { describe, it, expect, beforeEach, vi, type Mock } from "vitest"
import { setActivePinia, createPinia } from "pinia"
import { useConnectionStore } from "@/stores/connection"

// Mock @tauri-apps/api/core
const mockInvoke = vi.fn()
vi.mock("@tauri-apps/api/core", () => ({
  invoke: (...args: unknown[]) => mockInvoke(...args),
}))

beforeEach(() => {
  setActivePinia(createPinia())
  mockInvoke.mockReset()
})

describe("IPC contracts", () => {
  describe("start_backend invoke", () => {
    it("calls invoke with 'start_backend'", async () => {
      mockInvoke.mockResolvedValueOnce("Backend starting")

      const { invoke } = await import("@tauri-apps/api/core")
      const result = await invoke("start_backend")

      expect(mockInvoke).toHaveBeenCalledWith("start_backend")
      expect(result).toBe("Backend starting")
    })
  })

  describe("check_backend_health invoke", () => {
    it("calls invoke with 'check_backend_health'", async () => {
      mockInvoke.mockResolvedValueOnce("ok")

      const { invoke } = await import("@tauri-apps/api/core")
      const result = await invoke("check_backend_health")

      expect(mockInvoke).toHaveBeenCalledWith("check_backend_health")
      expect(result).toBe("ok")
    })
  })

  describe("proxy_request invoke", () => {
    it("calls invoke with path and body args", async () => {
      const echoResponse = JSON.stringify({
        echo: "hello",
        timestamp: "2026-03-11T00:00:00Z",
      })
      mockInvoke.mockResolvedValueOnce(echoResponse)

      const { invoke } = await import("@tauri-apps/api/core")
      const result = await invoke("proxy_request", {
        path: "/api/echo",
        body: JSON.stringify({ message: "hello" }),
      })

      expect(mockInvoke).toHaveBeenCalledWith("proxy_request", {
        path: "/api/echo",
        body: JSON.stringify({ message: "hello" }),
      })

      const parsed = JSON.parse(result as string)
      expect(parsed.echo).toBe("hello")
      expect(parsed.timestamp).toBeDefined()
    })

    it("can call proxy_request without body (GET)", async () => {
      mockInvoke.mockResolvedValueOnce('{"status":"ok","version":"0.1.0"}')

      const { invoke } = await import("@tauri-apps/api/core")
      await invoke("proxy_request", { path: "/health", body: null })

      expect(mockInvoke).toHaveBeenCalledWith("proxy_request", {
        path: "/health",
        body: null,
      })
    })
  })

  describe("connection store transitions", () => {
    it("transitions from loading to connected on health success", async () => {
      const store = useConnectionStore()
      expect(store.isLoading).toBe(true)
      expect(store.isConnected).toBe(false)

      // Simulate successful health check
      mockInvoke.mockResolvedValue("ok")

      store.setConnected()
      expect(store.isConnected).toBe(true)
      expect(store.isLoading).toBe(false)
    })

    it("transitions to reconnecting when connection lost", () => {
      const store = useConnectionStore()

      // First, become connected
      store.setConnected()
      expect(store.isConnected).toBe(true)

      // Then lose connection
      store.setDisconnected()
      expect(store.isConnected).toBe(false)
      expect(store.reconnecting).toBe(true)
      expect(store.isReconnecting).toBe(true)
    })

    it("recovers from reconnecting to connected", () => {
      const store = useConnectionStore()

      // Connect -> disconnect -> reconnect
      store.setConnected()
      store.setDisconnected()
      expect(store.isReconnecting).toBe(true)

      store.setConnected()
      expect(store.isConnected).toBe(true)
      expect(store.reconnecting).toBe(false)
      expect(store.isReconnecting).toBe(false)
    })

    it("sets error state on startup failure", () => {
      const store = useConnectionStore()

      store.setError("Backend failed to start within 30 seconds")
      expect(store.isConnected).toBe(false)
      expect(store.isLoading).toBe(false)
      expect(store.error).toBe("Backend failed to start within 30 seconds")
    })
  })
})
