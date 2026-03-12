<script setup lang="ts">
import type { Personality } from "@/types/models"
import AvatarCircle from "./AvatarCircle.vue"
import ModelBadge from "./ModelBadge.vue"
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuTrigger,
} from "@/components/ui/context-menu"

defineProps<{
  personality: Personality
  selected?: boolean
  projectView?: boolean
}>()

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
        <AvatarCircle :name="personality.name" :color="personality.avatar_color" size="sm" />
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
