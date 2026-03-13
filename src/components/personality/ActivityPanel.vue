<script setup lang="ts">
import { ref, computed } from "vue"
import { Icon } from "@iconify/vue"
import { useOrchestrationStore } from "@/stores/orchestration"
import type { Personality, PersonalityStatus } from "@/types/models"

const props = defineProps<{
  personality: Personality
  conversationId: string | null
}>()

const orchestrationStore = useOrchestrationStore()
const showLogs = ref(false)
const expandedLogId = ref<string | null>(null)

const status = computed<PersonalityStatus>(() =>
  orchestrationStore.getStatus(props.personality.id)
)

const usage = computed(() =>
  orchestrationStore.getUsage(props.personality.id)
)

const logs = computed(() =>
  orchestrationStore.getLogs(props.personality.id).slice(-10).reverse()
)

const thinkingLabels = ["Thinking", "Pondering", "Mulling it over", "Considering", "Reflecting"]
const thinkingLabel = thinkingLabels[Math.floor(Math.random() * thinkingLabels.length)]

const statusConfig = computed(() => {
  const configs: Record<PersonalityStatus, { color: string; label: string }> = {
    idle: { color: "bg-gray-400", label: "Idle" },
    evaluating: { color: "bg-yellow-400 animate-pulse", label: `${thinkingLabel}...` },
    streaming: { color: "bg-green-400 animate-pulse", label: "Responding" },
    done: { color: "bg-blue-400", label: "Done" },
    error: { color: "bg-red-500", label: "Error" },
    limit_reached: { color: "bg-amber-500", label: "Limit Reached" },
  }
  return configs[status.value] ?? configs.idle
})

const tokenPercent = computed(() => {
  if (!usage.value || !usage.value.token_limit) return null
  return Math.min(100, Math.round((usage.value.tokens_used / usage.value.token_limit) * 100))
})

const messagePercent = computed(() => {
  if (!usage.value || !usage.value.message_limit) return null
  return Math.min(100, Math.round((usage.value.messages_sent / usage.value.message_limit) * 100))
})

function formatEventType(eventType: string): string {
  return eventType.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase())
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit", second: "2-digit" })
}

function parseDetail(detail: string): string {
  try {
    return JSON.stringify(JSON.parse(detail), null, 2)
  } catch {
    return detail
  }
}
</script>

<template>
  <div class="px-3 pb-2 pt-0.5 space-y-2 text-xs">
    <!-- Status row -->
    <div class="flex items-center gap-1.5">
      <span class="h-2 w-2 rounded-full" :class="statusConfig.color" />
      <span class="text-muted-foreground">{{ statusConfig.label }}</span>
    </div>

    <!-- Token usage -->
    <div v-if="usage" class="space-y-1.5">
      <div class="flex items-center justify-between text-muted-foreground">
        <span>Tokens</span>
        <span>{{ usage.tokens_used }} / {{ usage.token_limit ?? 'unlimited' }}</span>
      </div>
      <div v-if="tokenPercent !== null" class="h-1 w-full rounded-full bg-muted overflow-hidden">
        <div
          class="h-full rounded-full transition-all"
          :class="tokenPercent >= 90 ? 'bg-amber-500' : 'bg-primary'"
          :style="{ width: `${tokenPercent}%` }"
        />
      </div>

      <div class="flex items-center justify-between text-muted-foreground">
        <span>Messages</span>
        <span>{{ usage.messages_sent }} / {{ usage.message_limit ?? 'unlimited' }}</span>
      </div>
      <div v-if="messagePercent !== null" class="h-1 w-full rounded-full bg-muted overflow-hidden">
        <div
          class="h-full rounded-full transition-all"
          :class="messagePercent >= 90 ? 'bg-amber-500' : 'bg-primary'"
          :style="{ width: `${messagePercent}%` }"
        />
      </div>
    </div>

    <!-- No usage data message -->
    <div v-else class="text-muted-foreground">
      No usage data yet
    </div>

    <!-- View Logs toggle -->
    <button
      v-if="logs.length > 0"
      class="flex items-center gap-1 text-muted-foreground hover:text-foreground transition-colors"
      @click.stop="showLogs = !showLogs"
    >
      <Icon
        icon="lucide:chevron-right"
        class="h-3 w-3 transition-transform"
        :class="showLogs ? 'rotate-90' : ''"
      />
      <span>View Logs ({{ logs.length }})</span>
    </button>

    <!-- Logs list -->
    <div v-if="showLogs && logs.length > 0" class="space-y-1 pl-4 border-l border-border">
      <div
        v-for="log in logs"
        :key="log.id"
        class="text-muted-foreground"
      >
        <button
          class="flex w-full items-start gap-2 text-left hover:text-foreground transition-colors"
          @click.stop="expandedLogId = expandedLogId === log.id ? null : log.id"
        >
          <span class="shrink-0 text-[10px]">{{ formatTime(log.created_at) }}</span>
          <span class="truncate">{{ formatEventType(log.event_type) }}</span>
          <Icon
            icon="lucide:chevron-right"
            class="ml-auto h-3 w-3 shrink-0 transition-transform"
            :class="expandedLogId === log.id ? 'rotate-90' : ''"
          />
        </button>
        <pre
          v-if="expandedLogId === log.id && log.detail"
          class="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-all rounded bg-muted p-2 text-[10px]"
        >{{ parseDetail(log.detail) }}</pre>
      </div>
    </div>
  </div>
</template>
