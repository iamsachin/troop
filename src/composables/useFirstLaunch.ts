import { computed, ref, onMounted } from "vue"
import { useSettingsStore } from "@/stores/settings"

/**
 * Detects whether this is the user's first launch (no API key configured).
 * Stubbed for now -- will check keyring in Plan 03.
 */
export function useFirstLaunch() {
  const settingsStore = useSettingsStore()
  const hasApiKey = ref(false)
  const checked = ref(false)

  const isFirstLaunch = computed(() => {
    if (!checked.value) return false
    return !settingsStore.firstLaunchComplete && !hasApiKey.value
  })

  async function checkForApiKeys() {
    try {
      // Stub: will check keyring via Tauri invoke in Plan 03
      hasApiKey.value = false
    } catch {
      hasApiKey.value = false
    } finally {
      checked.value = true
    }
  }

  onMounted(() => {
    checkForApiKeys()
  })

  return {
    isFirstLaunch,
    hasApiKey,
    checked,
    checkForApiKeys,
  }
}
