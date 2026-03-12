import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { invoke } from "@tauri-apps/api/core"
import type { Project } from "@/types/models"

export const useProjectStore = defineStore("projects", () => {
  const projects = ref<Project[]>([])
  const currentProjectId = ref<string | null>(null)
  const loading = ref(false)

  const currentProject = computed(() =>
    projects.value.find((p) => p.id === currentProjectId.value) ?? null,
  )

  /** Load the current project ID from app_state in backend. */
  async function loadCurrentProjectId() {
    try {
      const response = await invoke<string>("proxy_request", {
        path: "api/app-state/current_project_id",
      })
      const data = JSON.parse(response) as { key: string; value: string }
      currentProjectId.value = data.value
    } catch {
      // No current project saved yet
      currentProjectId.value = null
    }
  }

  /** Save the current project ID to app_state in backend. */
  async function saveCurrentProjectId(id: string) {
    await invoke<string>("proxy_request", {
      path: "api/app-state/current_project_id",
      method: "PUT",
      body: JSON.stringify({ value: id }),
    })
  }

  /** Fetch all projects and load the current project ID. */
  async function fetchAll() {
    loading.value = true
    try {
      const response = await invoke<string>("proxy_request", {
        path: "api/projects/",
      })
      projects.value = JSON.parse(response) as Project[]
      await loadCurrentProjectId()

      // Default to first project if none selected
      if (currentProjectId.value === null && projects.value.length > 0) {
        await switchTo(projects.value[0].id)
      }
    } finally {
      loading.value = false
    }
  }

  /** Create a new project. */
  async function create(name: string): Promise<Project> {
    const response = await invoke<string>("proxy_request", {
      path: "api/projects/",
      body: JSON.stringify({ name }),
    })
    const created = JSON.parse(response) as Project
    projects.value.unshift(created)
    return created
  }

  /** Update a project's name. */
  async function update(id: string, name: string): Promise<Project> {
    const response = await invoke<string>("proxy_request", {
      path: `api/projects/${id}`,
      method: "PUT",
      body: JSON.stringify({ name }),
    })
    const updated = JSON.parse(response) as Project
    const idx = projects.value.findIndex((p) => p.id === id)
    if (idx !== -1) projects.value[idx] = updated
    return updated
  }

  /** Delete a project. */
  async function remove(id: string): Promise<void> {
    await invoke<string>("proxy_request", {
      path: `api/projects/${id}`,
      method: "DELETE",
    })
    projects.value = projects.value.filter((p) => p.id !== id)

    // If deleted project was current, switch to first available
    if (currentProjectId.value === id) {
      if (projects.value.length > 0) {
        await switchTo(projects.value[0].id)
      } else {
        currentProjectId.value = null
      }
    }
  }

  /** Switch to a different project. */
  async function switchTo(id: string) {
    currentProjectId.value = id
    await saveCurrentProjectId(id)
  }

  return {
    projects,
    currentProjectId,
    currentProject,
    loading,
    fetchAll,
    create,
    update,
    remove,
    switchTo,
  }
})
