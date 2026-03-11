import { computed, ref, onMounted } from "vue"
import { useSettingsStore } from "@/stores/settings"
import { hasAnyKey } from "@/composables/useApiKeys"

/**
 * Detects whether this is the user's first launch (no API key configured).
 * Uses the OS keychain via useApiKeys to check for existing keys.
 */
export function useFirstLaunch() {
  const settingsStore = useSettingsStore()
  const hasApiKeyValue = ref(false)
  const checked = ref(false)

  const isFirstLaunch = computed(() => {
    if (!checked.value) return false
    return !settingsStore.firstLaunchComplete && !hasApiKeyValue.value
  })

  async function checkForApiKeys() {
    try {
      hasApiKeyValue.value = await hasAnyKey()
    } catch {
      hasApiKeyValue.value = false
    } finally {
      checked.value = true
    }
  }

  function completeFirstLaunch() {
    settingsStore.completeFirstLaunch()
  }

  onMounted(() => {
    checkForApiKeys()
  })

  return {
    isFirstLaunch,
    hasApiKey: hasApiKeyValue,
    checked,
    checkForApiKeys,
    completeFirstLaunch,
  }
}
