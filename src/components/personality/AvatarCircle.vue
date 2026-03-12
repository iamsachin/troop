<script setup lang="ts">
import { computed } from "vue"

const props = defineProps<{
  name: string
  color: string
  size?: "sm" | "md" | "lg"
}>()

const initials = computed(() => {
  return props.name
    .split(/\s+/)
    .slice(0, 2)
    .map(w => w[0]?.toUpperCase() ?? "")
    .join("")
})

const sizeClasses: Record<string, string> = {
  sm: "h-8 w-8 text-xs",
  md: "h-10 w-10 text-sm",
  lg: "h-12 w-12 text-base",
}
</script>

<template>
  <div
    class="flex items-center justify-center rounded-full font-medium text-white shrink-0"
    :class="sizeClasses[size ?? 'md']"
    :style="{ backgroundColor: color }"
  >
    {{ initials }}
  </div>
</template>
