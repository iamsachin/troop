import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { invoke } from "@tauri-apps/api/core"
import type {
  PersonalityStatus,
  PersonalityUsage,
  ActivityLogEntry,
} from "@/types/models"

export const useOrchestrationStore = defineStore("orchestration", () => {
  const personalityStatuses = ref<Map<string, PersonalityStatus>>(new Map())
  const personalityUsage = ref<Map<string, PersonalityUsage>>(new Map())
  const personalityErrors = ref<Map<string, string>>(new Map())
  const activityLogs = ref<Map<string, ActivityLogEntry[]>>(new Map())
  const isOrchestrating = ref(false)

  // --- Getters ---

  function getStatus(personalityId: string): PersonalityStatus {
    return personalityStatuses.value.get(personalityId) ?? "idle"
  }

  function getUsage(personalityId: string): PersonalityUsage | undefined {
    return personalityUsage.value.get(personalityId)
  }

  function getError(personalityId: string): string | undefined {
    return personalityErrors.value.get(personalityId)
  }

  function getLogs(personalityId: string): ActivityLogEntry[] {
    return activityLogs.value.get(personalityId) ?? []
  }

  const isAnyStreaming = computed(() => {
    for (const status of personalityStatuses.value.values()) {
      if (status === "streaming") return true
    }
    return false
  })

  // --- Actions ---

  function setStatus(personalityId: string, status: PersonalityStatus) {
    const newMap = new Map(personalityStatuses.value)
    newMap.set(personalityId, status)
    personalityStatuses.value = newMap
  }

  function setRelevance(personalityId: string, relevant: boolean) {
    if (!relevant) {
      setStatus(personalityId, "idle")
    }
  }

  function setError(personalityId: string, message: string) {
    const newErrors = new Map(personalityErrors.value)
    newErrors.set(personalityId, message)
    personalityErrors.value = newErrors
    setStatus(personalityId, "error")
  }

  function updateUsage(
    personalityId: string,
    usage: { prompt_tokens?: number; completion_tokens?: number },
  ) {
    const newMap = new Map(personalityUsage.value)
    const existing = newMap.get(personalityId) ?? {
      tokens_used: 0,
      messages_sent: 0,
      token_limit: null,
      message_limit: null,
    }
    const totalNew = (usage.prompt_tokens ?? 0) + (usage.completion_tokens ?? 0)
    newMap.set(personalityId, {
      ...existing,
      tokens_used: existing.tokens_used + totalNew,
      messages_sent: existing.messages_sent + 1,
    })
    personalityUsage.value = newMap
  }

  function addLogEntry(personalityId: string, entry: ActivityLogEntry) {
    const newLogs = new Map(activityLogs.value)
    const existing = newLogs.get(personalityId) ?? []
    newLogs.set(personalityId, [...existing, entry])
    activityLogs.value = newLogs
  }

  function startOrchestration(personalityIds: string[]) {
    const newStatuses = new Map(personalityStatuses.value)
    const newErrors = new Map(personalityErrors.value)
    for (const pid of personalityIds) {
      newStatuses.set(pid, "evaluating")
      newErrors.delete(pid)
    }
    personalityStatuses.value = newStatuses
    personalityErrors.value = newErrors
    isOrchestrating.value = true
  }

  function finishOrchestration() {
    isOrchestrating.value = false
    const newStatuses = new Map(personalityStatuses.value)
    for (const [pid, status] of newStatuses) {
      if (status === "streaming") {
        newStatuses.set(pid, "done")
      }
    }
    personalityStatuses.value = newStatuses
  }

  async function loadUsage(conversationId: string) {
    try {
      const response = await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/usage`,
      })
      const usageData = JSON.parse(response) as Array<{
        personality_id: string
        tokens_used: number
        messages_sent: number
        token_limit: number | null
        message_limit: number | null
      }>
      const newMap = new Map<string, PersonalityUsage>()
      for (const row of usageData) {
        newMap.set(row.personality_id, {
          tokens_used: row.tokens_used,
          messages_sent: row.messages_sent,
          token_limit: row.token_limit,
          message_limit: row.message_limit,
        })
      }
      personalityUsage.value = newMap
    } catch (err) {
      console.error("loadUsage error:", err)
    }
  }

  async function resetUsageForPersonality(conversationId: string, personalityId: string) {
    try {
      await invoke<string>("proxy_request", {
        path: `api/conversations/${conversationId}/usage/${personalityId}`,
        method: "DELETE",
      })
      const newMap = new Map(personalityUsage.value)
      newMap.delete(personalityId)
      personalityUsage.value = newMap
      // Also reset status from limit_reached back to idle
      if (getStatus(personalityId) === "limit_reached") {
        setStatus(personalityId, "idle")
      }
    } catch (err) {
      console.error("resetUsageForPersonality error:", err)
    }
  }

  function clear() {
    personalityStatuses.value = new Map()
    personalityUsage.value = new Map()
    personalityErrors.value = new Map()
    activityLogs.value = new Map()
    isOrchestrating.value = false
  }

  return {
    // State
    personalityStatuses,
    personalityUsage,
    personalityErrors,
    activityLogs,
    isOrchestrating,
    // Getters
    getStatus,
    getUsage,
    getError,
    getLogs,
    isAnyStreaming,
    // Actions
    setStatus,
    setRelevance,
    setError,
    updateUsage,
    addLogEntry,
    startOrchestration,
    finishOrchestration,
    loadUsage,
    resetUsageForPersonality,
    clear,
  }
})
