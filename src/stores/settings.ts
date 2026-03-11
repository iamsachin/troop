import { defineStore } from "pinia"
import { ref } from "vue"

export type ThemeMode = "system" | "dark" | "light"

export const useSettingsStore = defineStore("settings", () => {
  const themePreference = ref<ThemeMode>("dark")
  const firstLaunchComplete = ref(false)

  function setTheme(mode: ThemeMode) {
    themePreference.value = mode
  }

  function completeFirstLaunch() {
    firstLaunchComplete.value = true
  }

  return {
    themePreference,
    firstLaunchComplete,
    setTheme,
    completeFirstLaunch,
  }
})
