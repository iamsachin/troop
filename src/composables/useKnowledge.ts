import { ref, watch, type Ref } from "vue"
import { invoke } from "@tauri-apps/api/core"
import type { KnowledgeAttachment } from "@/types/models"

/**
 * Composable for managing knowledge attachments for a personality.
 * Provides CRUD operations via Tauri IPC proxy.
 */
export function useKnowledge(personalityId: Ref<string>) {
  const attachments = ref<KnowledgeAttachment[]>([])
  const loading = ref(false)

  async function loadAttachments() {
    loading.value = true
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/knowledge/${personalityId.value}`,
      })
      attachments.value = JSON.parse(response) as KnowledgeAttachment[]
    } catch (err) {
      console.error("Failed to load knowledge attachments:", err)
      attachments.value = []
    } finally {
      loading.value = false
    }
  }

  async function addText(name: string, content: string) {
    const response = await invoke<string>("proxy_request", {
      path: `api/knowledge/${personalityId.value}`,
      method: "POST",
      body: JSON.stringify({ type: "text", name, content }),
    })
    const attachment = JSON.parse(response) as KnowledgeAttachment
    attachments.value.push(attachment)
    return attachment
  }

  async function addUrl(url: string) {
    const response = await invoke<string>("proxy_request", {
      path: `api/knowledge/${personalityId.value}`,
      method: "POST",
      body: JSON.stringify({ type: "url", name: url, source_url: url }),
    })
    const attachment = JSON.parse(response) as KnowledgeAttachment
    attachments.value.push(attachment)
    return attachment
  }

  async function addFile(filePath: string, name: string) {
    const response = await invoke<string>("proxy_request", {
      path: `api/knowledge/${personalityId.value}`,
      method: "POST",
      body: JSON.stringify({ type: "file", name, file_path: filePath }),
    })
    const attachment = JSON.parse(response) as KnowledgeAttachment
    attachments.value.push(attachment)
    return attachment
  }

  async function removeAttachment(id: string) {
    await invoke<string>("proxy_request", {
      path: `api/knowledge/${id}`,
      method: "DELETE",
    })
    attachments.value = attachments.value.filter((a) => a.id !== id)
  }

  async function refreshAttachment(id: string) {
    const response = await invoke<string>("proxy_request", {
      path: `api/knowledge/${id}/refresh`,
      method: "POST",
    })
    const updated = JSON.parse(response) as KnowledgeAttachment
    const idx = attachments.value.findIndex((a) => a.id === id)
    if (idx !== -1) {
      attachments.value[idx] = updated
    }
    return updated
  }

  // Auto-load when personalityId changes
  watch(personalityId, (newId) => {
    if (newId) loadAttachments()
  }, { immediate: true })

  return {
    attachments,
    loading,
    loadAttachments,
    addText,
    addUrl,
    addFile,
    removeAttachment,
    refreshAttachment,
  }
}
