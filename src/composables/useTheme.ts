import { useColorMode } from "@vueuse/core"
import { computed } from "vue"

export type ThemeMode = "system" | "dark" | "light"

/**
 * Three-way dark mode toggle using @vueuse/core useColorMode.
 * Defaults to dark on first launch. Persists choice to localStorage.
 */
export function useTheme() {
  const colorMode = useColorMode({
    attribute: "class",
    modes: {
      dark: "dark",
      light: "light",
    },
    initialValue: "dark",
    storageKey: "troop-color-mode",
  })

  // colorMode.value is the resolved value (auto gets resolved to actual preference).
  // colorMode.store.value is the raw stored preference ("auto", "dark", "light").
  const mode = computed<ThemeMode>({
    get() {
      const stored = colorMode.store.value
      if (stored === "auto") return "system"
      return stored as ThemeMode
    },
    set(value: ThemeMode) {
      colorMode.store.value = value === "system" ? "auto" : value
    },
  })

  return { mode }
}
