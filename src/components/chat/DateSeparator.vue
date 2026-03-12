<script setup lang="ts">
import { computed } from "vue"

const props = defineProps<{
  date: string
}>()

const label = computed(() => {
  const d = new Date(props.date)
  const now = new Date()

  // Reset to midnight for comparison
  const target = new Date(d.getFullYear(), d.getMonth(), d.getDate())
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())

  const diffDays = Math.round((today.getTime() - target.getTime()) / (1000 * 60 * 60 * 24))

  if (diffDays === 0) return "Today"
  if (diffDays === 1) return "Yesterday"

  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" })
})
</script>

<template>
  <div class="flex items-center gap-3 px-4 py-2">
    <div class="h-px flex-1 bg-border" />
    <span class="text-xs font-medium text-muted-foreground">{{ label }}</span>
    <div class="h-px flex-1 bg-border" />
  </div>
</template>
