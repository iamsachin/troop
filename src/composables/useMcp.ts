import { ref, watch, type Ref } from "vue"
import { invoke } from "@tauri-apps/api/core"
import type { McpServer } from "@/types/models"

/**
 * Composable for managing MCP server configurations for a personality.
 * Provides CRUD operations via Tauri IPC proxy.
 */
export function useMcp(personalityId: Ref<string>) {
  const servers = ref<McpServer[]>([])
  const loading = ref(false)

  async function loadServers() {
    loading.value = true
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/mcp/${personalityId.value}`,
      })
      const raw = JSON.parse(response) as McpServer[]
      // Ensure args and env are properly typed
      servers.value = raw.map((s) => ({
        ...s,
        args: Array.isArray(s.args) ? s.args : typeof s.args === "string" ? JSON.parse(s.args) : [],
        env: typeof s.env === "object" && s.env !== null ? s.env : typeof s.env === "string" ? JSON.parse(s.env) : {},
      }))
    } catch (err) {
      console.error("Failed to load MCP servers:", err)
      servers.value = []
    } finally {
      loading.value = false
    }
  }

  async function addServer(config: { name: string; command: string; args: string[]; env: Record<string, string> }) {
    const response = await invoke<string>("proxy_request", {
      path: `api/mcp/${personalityId.value}`,
      method: "POST",
      body: JSON.stringify(config),
    })
    const server = JSON.parse(response) as McpServer
    servers.value.push(server)
    return server
  }

  async function updateServer(id: string, updates: Partial<McpServer>) {
    const response = await invoke<string>("proxy_request", {
      path: `api/mcp/${id}`,
      method: "PUT",
      body: JSON.stringify(updates),
    })
    const updated = JSON.parse(response) as McpServer
    const idx = servers.value.findIndex((s) => s.id === id)
    if (idx !== -1) {
      servers.value[idx] = {
        ...updated,
        args: Array.isArray(updated.args) ? updated.args : [],
        env: typeof updated.env === "object" && updated.env !== null ? updated.env : {},
      }
    }
    return updated
  }

  async function removeServer(id: string) {
    await invoke<string>("proxy_request", {
      path: `api/mcp/${id}`,
      method: "DELETE",
    })
    servers.value = servers.value.filter((s) => s.id !== id)
  }

  // Auto-load when personalityId changes
  watch(personalityId, (newId) => {
    if (newId) loadServers()
  }, { immediate: true })

  return {
    servers,
    loading,
    loadServers,
    addServer,
    updateServer,
    removeServer,
  }
}
