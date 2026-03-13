<script setup lang="ts">
import { computed } from "vue"
import { Icon } from "@iconify/vue"
import AvatarCircle from "@/components/personality/AvatarCircle.vue"
import MarkdownRenderer from "@/components/chat/MarkdownRenderer.vue"
import MentionChip from "@/components/chat/MentionChip.vue"
import ToolCallIndicator from "@/components/chat/ToolCallIndicator.vue"
import UrlPreviewCard from "@/components/chat/UrlPreviewCard.vue"
import { useMention, type MentionSegment } from "@/composables/useMention"
import { usePersonalityStore } from "@/stores/personalities"
import type { Message, Personality, ToolCallEvent, UrlPreview } from "@/types/models"

const props = withDefaults(defineProps<{
  message: Message
  personality: Personality | null
  isStreaming?: boolean
  isError?: boolean
  urlPreviews?: UrlPreview[]
  toolCalls?: ToolCallEvent[]
}>(), {
  isStreaming: false,
  isError: false,
  urlPreviews: undefined,
  toolCalls: undefined,
})

const emit = defineEmits<{
  stop: []
  retry: []
}>()

const personalityStore = usePersonalityStore()
const { getMentionSegments } = useMention()

const USER_COLOR = "#64748b"
const PRIMARY_COLOR = "#6366f1" // indigo for @all chips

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
const isUser = computed(() => props.message.role === "user")
const borderColor = computed(() =>
  isAssistant.value ? props.personality?.avatar_color ?? USER_COLOR : "transparent"
)

/** For user messages, split content into text/mention segments for chip rendering. */
const mentionSegments = computed<MentionSegment[]>(() => {
  if (!isUser.value) return []
  return getMentionSegments(props.message.content)
})

/** Whether user message has any mentions (determines rendering path). */
const hasMentions = computed(() =>
  isUser.value && mentionSegments.value.some(s => s.type === "mention"),
)

/** Look up the avatar color for a mention chip by personality ID. */
function chipColor(personalityId?: string): string {
  if (!personalityId || personalityId === "all") return PRIMARY_COLOR
  const p = personalityStore.personalities.find(x => x.id === personalityId)
  return p?.avatar_color ?? PRIMARY_COLOR
}
</script>

<template>
  <div
    class="group flex gap-3 px-4 py-3"
    :class="isError ? 'bg-red-500/5' : ''"
    :style="{
      borderLeft: isAssistant ? `3px solid ${isError ? '#ef4444' : borderColor}` : '3px solid transparent',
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

      <!-- Tool call indicators (above assistant message content) -->
      <ToolCallIndicator v-if="isAssistant && toolCalls && toolCalls.length > 0" :tool-calls="toolCalls" />

      <!-- Message body -->
      <div class="text-sm" :class="isError ? 'text-red-400' : 'text-foreground'">
        <div v-if="isError" class="flex items-start gap-2">
          <Icon icon="lucide:alert-circle" class="h-4 w-4 mt-0.5 shrink-0 text-red-500" />
          <span>{{ message.content.replace(/^\[Error:\s*/, '').replace(/\]$/, '') }}</span>
        </div>
        <!-- User messages with mentions: render segments with inline chips -->
        <template v-else-if="hasMentions">
          <span class="whitespace-pre-wrap"><template v-for="(seg, i) in mentionSegments" :key="i"><template v-if="seg.type === 'text'">{{ seg.content }}</template><MentionChip
              v-else
              :name="seg.content"
              :color="chipColor(seg.personalityId)"
            /></template></span>
        </template>
        <!-- Assistant messages (or user messages without mentions): use MarkdownRenderer -->
        <MarkdownRenderer
          v-else
          :content="message.content"
          :streaming="isStreaming"
        />
      </div>

      <!-- URL preview card (below user messages) -->
      <UrlPreviewCard v-if="isUser && urlPreviews && urlPreviews.length > 0" :previews="urlPreviews" />

      <!-- Retry button for error messages -->
      <button
        v-if="isError"
        class="mt-2 flex items-center gap-1 rounded-md border border-red-500/30 px-2 py-1 text-xs text-red-400 transition-colors hover:bg-red-500/10"
        @click="emit('retry')"
      >
        <Icon icon="lucide:refresh-cw" class="h-3 w-3" />
        Retry
      </button>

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
