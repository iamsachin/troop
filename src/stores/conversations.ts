import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { invoke } from "@tauri-apps/api/core"
import { toast } from "vue-sonner"
import type { Conversation } from "@/types/models"

export const useConversationStore = defineStore("conversations", () => {
  const conversations = ref<Conversation[]>([])
  const currentId = ref<string | null>(null)
  const loading = ref(false)

  /** Currently active conversation (derived). */
  const current = computed(() =>
    conversations.value.find(c => c.id === currentId.value) ?? null
  )

  // --- Actions ---

  async function fetchForProject(projectId: string) {
    loading.value = true
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/projects/${projectId}/conversations`,
      })
      conversations.value = JSON.parse(response)
    } catch (err) {
      toast.error("Failed to load conversations")
      console.error("fetchForProject conversations error:", err)
    } finally {
      loading.value = false
    }
  }

  async function create(projectId: string): Promise<Conversation | null> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/projects/${projectId}/conversations`,
        body: JSON.stringify({ project_id: projectId }),
      })
      const created = JSON.parse(response) as Conversation
      conversations.value.unshift(created)
      return created
    } catch (err) {
      toast.error("Failed to create conversation")
      console.error("create conversation error:", err)
      return null
    }
  }

  async function rename(id: string, title: string): Promise<boolean> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/conversations/${id}`,
        body: JSON.stringify({ title }),
        method: "PUT",
      })
      const updated = JSON.parse(response) as Conversation
      const idx = conversations.value.findIndex(c => c.id === id)
      if (idx !== -1) conversations.value[idx] = updated
      return true
    } catch (err) {
      toast.error("Failed to rename conversation")
      console.error("rename conversation error:", err)
      return false
    }
  }

  async function remove(id: string): Promise<boolean> {
    try {
      await invoke<string>("proxy_request", {
        path: `api/conversations/${id}`,
        method: "DELETE",
      })
      conversations.value = conversations.value.filter(c => c.id !== id)
      if (currentId.value === id) currentId.value = null
      toast.success("Conversation deleted")
      return true
    } catch (err) {
      toast.error("Failed to delete conversation")
      console.error("remove conversation error:", err)
      return false
    }
  }

  function switchTo(id: string | null) {
    currentId.value = id
  }

  return {
    conversations,
    currentId,
    loading,
    current,
    fetchForProject,
    create,
    rename,
    remove,
    switchTo,
  }
})
