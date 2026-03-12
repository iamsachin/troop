<script setup lang="ts">
import { ref, computed } from "vue"
import { Icon } from "@iconify/vue"
import type { Personality } from "@/types/models"
import { useMessageStore } from "@/stores/messages"
import { useOrchestrationStore } from "@/stores/orchestration"
import { Switch } from "@/components/ui/switch"
import { Badge } from "@/components/ui/badge"
import AvatarCircle from "./AvatarCircle.vue"
import ModelBadge from "./ModelBadge.vue"
import ActivityPanel from "./ActivityPanel.vue"
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuTrigger,
} from "@/components/ui/context-menu"

const props = defineProps<{
  personality: Personality
  selected?: boolean
  projectView?: boolean
  enabled?: boolean
  conversationId?: string | null
}>()

const messageStore = useMessageStore()
const orchestrationStore = useOrchestrationStore()

const isStreaming = computed(() => messageStore.streamingPersonalityIds.has(props.personality.id))
const personalityStatus = computed(() => orchestrationStore.getStatus(props.personality.id))
const isLimitReached = computed(() => personalityStatus.value === "limit_reached")
const isError = computed(() => personalityStatus.value === "error")

const expanded = ref(false)

// Default enabled to true if prop not provided (library view)
const isEnabled = computed(() => props.enabled !== undefined ? props.enabled : true)

const emit = defineEmits<{
  select: []
  edit: []
  delete: []
  duplicate: []
  toggle: [enabled: boolean]
}>()

function handleToggle(checked: boolean) {
  emit("toggle", checked)
}

function handleCardClick() {
  emit("select")
}

function toggleExpand(e: Event) {
  // Don't expand when clicking the switch
  if ((e.target as HTMLElement)?.closest("[data-slot='switch']")) return
  expanded.value = !expanded.value
}
</script>

<template>
  <ContextMenu>
    <ContextMenuTrigger as-child>
      <div
        class="rounded-lg cursor-pointer transition-all"
        :class="[
          selected ? 'ring-2 ring-primary bg-accent/30' : '',
          isStreaming ? 'streaming-card' : '',
          !isEnabled ? 'opacity-50 grayscale' : '',
          isLimitReached ? 'opacity-75' : '',
        ]"
        :style="isStreaming ? { '--stream-color': personality.avatar_color } as any : undefined"
      >
        <!-- Main card row -->
        <div
          class="flex items-center gap-3 p-3"
          @click="handleCardClick"
          @dblclick="emit('edit')"
        >
          <div class="relative shrink-0" @click.stop="toggleExpand">
            <AvatarCircle :name="personality.name" :color="personality.avatar_color" size="sm" />
            <!-- Streaming dot -->
            <span
              v-if="isStreaming"
              class="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-background animate-pulse"
              :style="{ backgroundColor: '#22c55e' }"
            />
            <!-- Error dot -->
            <span
              v-if="isError && !isStreaming"
              class="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-background bg-red-500"
            />
          </div>

          <div class="flex flex-col gap-0.5 min-w-0 flex-1">
            <div class="flex items-center gap-1.5">
              <span class="text-sm font-medium truncate">{{ personality.name }}</span>
              <span v-if="isStreaming" class="text-[10px] text-emerald-400 animate-pulse shrink-0">typing...</span>
              <Badge
                v-if="isLimitReached"
                class="bg-amber-500/15 text-amber-500 border-amber-500/25 text-[10px] px-1.5 py-0 h-4"
              >
                Limit reached
              </Badge>
            </div>
            <ModelBadge :provider="personality.provider" :model="personality.model" />
          </div>

          <!-- Toggle switch (project view only) -->
          <div v-if="projectView" class="shrink-0 flex items-center gap-1.5">
            <Icon
              icon="lucide:chevron-down"
              class="h-3 w-3 text-muted-foreground transition-transform"
              :class="expanded ? 'rotate-180' : ''"
              @click.stop="toggleExpand($event)"
            />
            <Switch
              :model-value="isEnabled"
              @update:model-value="handleToggle"
              @click.stop
            />
          </div>
        </div>

        <!-- Expandable activity panel -->
        <div v-if="expanded && projectView" class="border-t border-border/50">
          <ActivityPanel
            :personality="personality"
            :conversation-id="conversationId ?? null"
          />
        </div>
      </div>
    </ContextMenuTrigger>
    <ContextMenuContent class="w-40">
      <ContextMenuItem @click="emit('edit')">
        Edit
      </ContextMenuItem>
      <ContextMenuItem @click="emit('duplicate')">
        Duplicate
      </ContextMenuItem>
      <ContextMenuItem class="text-destructive" @click="emit('delete')">
        Delete
      </ContextMenuItem>
    </ContextMenuContent>
  </ContextMenu>
</template>

<style scoped>
.streaming-card {
  background-color: color-mix(in srgb, var(--stream-color) 8%, transparent);
}
</style>
