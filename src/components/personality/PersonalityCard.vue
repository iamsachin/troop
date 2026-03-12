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
        :class="selected ? 'ring-2 ring-primary bg-accent/30' : ''"
        @click="emit('select')"
        @dblclick="emit('edit')"
      >
        <div class="relative">
          <AvatarCircle :name="personality.name" :color="personality.avatar_color" size="sm" />
          <span
            v-if="isStreaming"
            class="absolute inset-0 animate-ping rounded-full opacity-40"
            :style="{ backgroundColor: personality.avatar_color }"
          />
        </div>
        <div class="flex flex-col gap-0.5 min-w-0 flex-1">
          <span class="text-sm font-medium truncate">{{ personality.name }}</span>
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
