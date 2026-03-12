<script setup lang="ts">
import { computed } from "vue"
import { Icon } from "@iconify/vue"
import AvatarCircle from "@/components/personality/AvatarCircle.vue"
import MarkdownRenderer from "@/components/chat/MarkdownRenderer.vue"
import type { Message, Personality } from "@/types/models"

const props = withDefaults(defineProps<{
  message: Message
  personality: Personality | null
  isStreaming?: boolean
}>(), {
  isStreaming: false,
})

const emit = defineEmits<{
  stop: []
}>()

const USER_COLOR = "#64748b"

const displayName = computed(() => {
  if (props.message.role === "user") return "You"
  return props.personality?.name ?? "Assistant"
})

const avatarColor = computed(() => {
  if (props.message.role === "user") return USER_COLOR
  return props.personality?.avatar_color ?? USER_COLOR
})

const avatarName = computed(() => {
  if (props.message.role === "user") return "You"
  return props.personality?.name ?? "AI"
})

const formattedTime = computed(() => {
  const date = new Date(props.message.created_at)
  const now = new Date()
  const isToday =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate()

  if (isToday) {
    return date.toLocaleTimeString(undefined, {
      hour: "numeric",
      minute: "2-digit",
    })
  }
  return date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  })
})

const isAssistant = computed(() => props.message.role === "assistant")
const borderColor = computed(() =>
  isAssistant.value ? props.personality?.avatar_color ?? USER_COLOR : "transparent"
)
</script>

<template>
  <div
    class="group flex gap-3 px-4 py-3"
    :style="{
      borderLeft: isAssistant ? `3px solid ${borderColor}` : '3px solid transparent',
    }"
  >
    <!-- Avatar -->
    <AvatarCircle
      :name="avatarName"
      :color="avatarColor"
      size="sm"
    />

    <!-- Content -->
    <div class="min-w-0 flex-1">
      <!-- Name + Timestamp -->
      <div class="mb-1 flex items-center gap-2">
        <span class="text-sm font-medium text-foreground">{{ displayName }}</span>
        <span class="text-xs text-muted-foreground">{{ formattedTime }}</span>
      </div>

      <!-- Message body -->
      <div class="text-sm text-foreground">
        <MarkdownRenderer
          :content="message.content"
          :streaming="isStreaming"
        />
      </div>

      <!-- Stop button during streaming -->
      <button
        v-if="isStreaming"
        class="mt-2 flex items-center gap-1 rounded-md border border-border px-2 py-1 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        @click="emit('stop')"
      >
        <Icon icon="lucide:square" class="h-3 w-3" />
        Stop
      </button>
    </div>
  </div>
</template>
