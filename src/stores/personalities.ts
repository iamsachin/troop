import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { invoke } from "@tauri-apps/api/core"
import { toast } from "vue-sonner"
import type { Personality } from "@/types/models"

export const usePersonalityStore = defineStore("personalities", () => {
  const personalities = ref<Personality[]>([])
  const selectedId = ref<string | null>(null)
  const loading = ref(false)
  /** Bumped on every toggle so watchers can react. */
  const toggleVersion = ref(0)

  /** Currently selected personality (derived). */
  const selected = computed(() =>
    personalities.value.find(p => p.id === selectedId.value) ?? null
  )

  /** All personalities in the library. */
  const libraryPersonalities = computed(() => personalities.value)

  // --- Actions ---

  async function fetchAll() {
    loading.value = true
    try {
      const response = await invoke<string>("proxy_request", {
        path: "api/personalities",
      })
      personalities.value = JSON.parse(response)
    } catch (err) {
      toast.error("Failed to load personalities")
      console.error("fetchAll personalities error:", err)
    } finally {
      loading.value = false
    }
  }

  async function fetchForProject(projectId: string): Promise<Personality[]> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/projects/${projectId}/personalities`,
      })
      return JSON.parse(response) as Personality[]
    } catch (err) {
      toast.error("Failed to load project personalities")
      console.error("fetchForProject error:", err)
      return []
    }
  }

  async function create(data: Omit<Personality, "id" | "created_at" | "updated_at">): Promise<Personality | null> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: "api/personalities",
        body: JSON.stringify(data),
      })
      const created = JSON.parse(response) as Personality
      personalities.value.unshift(created)
      toast.success(`Created "${created.name}"`)
      return created
    } catch (err) {
      toast.error("Failed to create personality")
      console.error("create personality error:", err)
      return null
    }
  }

  async function update(id: string, data: Partial<Omit<Personality, "id" | "created_at" | "updated_at">>): Promise<Personality | null> {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/personalities/${id}`,
        body: JSON.stringify(data),
        method: "PUT",
      })
      const updated = JSON.parse(response) as Personality
      const idx = personalities.value.findIndex(p => p.id === id)
      if (idx !== -1) personalities.value[idx] = updated
      toast.success(`Updated "${updated.name}"`)
      return updated
    } catch (err) {
      toast.error("Failed to update personality")
      console.error("update personality error:", err)
      return null
    }
  }

  async function remove(id: string): Promise<boolean> {
    try {
      await invoke<string>("proxy_request", {
        path: `api/personalities/${id}`,
        method: "DELETE",
      })
      personalities.value = personalities.value.filter(p => p.id !== id)
      if (selectedId.value === id) selectedId.value = null
      toast.success("Personality deleted")
      return true
    } catch (err) {
      toast.error("Failed to delete personality")
      console.error("remove personality error:", err)
      return false
    }
  }

  function select(id: string | null) {
    selectedId.value = id
  }

  async function assignToProject(projectId: string, personalityId: string): Promise<boolean> {
    try {
      await invoke<string>("proxy_request", {
        path: `api/projects/${projectId}/personalities`,
        body: JSON.stringify({ personality_id: personalityId }),
      })
      toast.success("Personality added to project")
      return true
    } catch (err) {
      toast.error("Failed to add personality to project")
      console.error("assignToProject error:", err)
      return false
    }
  }

  async function toggleEnabled(projectId: string, personalityId: string, enabled: boolean): Promise<boolean> {
    try {
      await invoke<string>("proxy_request", {
        path: `api/projects/${projectId}/personalities/${personalityId}/toggle`,
        body: JSON.stringify({ enabled }),
        method: "PUT",
      })
      toggleVersion.value++
      return true
    } catch (err) {
      toast.error("Failed to toggle personality")
      console.error("toggleEnabled error:", err)
      return false
    }
  }

  async function removeFromProject(projectId: string, personalityId: string): Promise<boolean> {
    try {
      await invoke<string>("proxy_request", {
        path: `api/projects/${projectId}/personalities/${personalityId}`,
        method: "DELETE",
      })
      toast.success("Personality removed from project")
      return true
    } catch (err) {
      toast.error("Failed to remove personality from project")
      console.error("removeFromProject error:", err)
      return false
    }
  }

  return {
    personalities,
    selectedId,
    loading,
    selected,
    libraryPersonalities,
    fetchAll,
    fetchForProject,
    create,
    update,
    remove,
    select,
    assignToProject,
    toggleVersion,
    toggleEnabled,
    removeFromProject,
  }
})
