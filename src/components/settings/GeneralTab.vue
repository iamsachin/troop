<script setup lang="ts">
import { useTheme, type ThemeMode } from "@/composables/useTheme"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Icon } from "@iconify/vue"
import { computed } from "vue"

const { mode } = useTheme()

const options: { value: ThemeMode; label: string; icon: string }[] = [
  { value: "system", label: "System", icon: "lucide:monitor" },
  { value: "dark", label: "Dark", icon: "lucide:moon" },
  { value: "light", label: "Light", icon: "lucide:sun" },
]

const effectiveTheme = computed(() => {
  if (mode.value === "system") {
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches
    return prefersDark ? "Dark" : "Light"
  }
  return mode.value === "dark" ? "Dark" : "Light"
})
</script>

<template>
  <div class="space-y-6">
    <div class="space-y-4">
      <div>
        <h3 class="text-sm font-medium text-foreground">Appearance</h3>
        <p class="mt-1 text-xs text-muted-foreground">
          Choose how Troop looks on your device.
        </p>
      </div>

      <ToggleGroup
        type="single"
        :model-value="mode"
        @update:model-value="(val: string) => { if (val) mode = val as ThemeMode }"
        class="justify-start"
      >
        <ToggleGroupItem
          v-for="opt in options"
          :key="opt.value"
          :value="opt.value"
          :aria-label="opt.label"
          class="gap-2 px-4"
        >
          <Icon :icon="opt.icon" class="h-4 w-4" />
          <span>{{ opt.label }}</span>
        </ToggleGroupItem>
      </ToggleGroup>

      <p class="text-xs text-muted-foreground">
        Currently: {{ effectiveTheme }}
      </p>
    </div>
  </div>
</template>
