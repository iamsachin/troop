<script setup lang="ts">
import { computed } from "vue"
import type { Personality } from "@/types/models"
import { useMessageStore } from "@/stores/messages"
import AvatarCircle from "./AvatarCircle.vue"
import ModelBadge from "./ModelBadge.vue"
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
}>()

const messageStore = useMessageStore()
const isStreaming = computed(() => messageStore.streamingPersonalityId === props.personality.id)

const emit = defineEmits<{
  select: []
  edit: []
  delete: []
  duplicate: []
}>()
</script>

<template>
  <ContextMenu>
    <ContextMenuTrigger as-child>
      <div
        class="flex items-center gap-3 rounded-lg p-3 cursor-pointer transition-colors hover:bg-accent/50"
        :class="[
          selected ? 'ring-2 ring-primary bg-accent/30' : '',
          isStreaming ? 'streaming-card' : '',
        ]"
        :style="isStreaming ? { '--stream-color': personality.avatar_color } as any : undefined"
        @click="emit('select')"
        @dblclick="emit('edit')"
      >
        <div class="relative shrink-0">
          <AvatarCircle :name="personality.name" :color="personality.avatar_color" size="sm" />
          <span
            v-if="isStreaming"
            class="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-background animate-pulse"
            :style="{ backgroundColor: '#22c55e' }"
          />
        </div>
        <div class="flex flex-col gap-0.5 min-w-0 flex-1">
          <div class="flex items-center gap-1.5">
            <span class="text-sm font-medium truncate">{{ personality.name }}</span>
            <span v-if="isStreaming" class="text-[10px] text-emerald-400 animate-pulse shrink-0">typing...</span>
          </div>
          <ModelBadge :provider="personality.provider" :model="personality.model" />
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
