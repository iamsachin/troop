<script setup lang="ts">
import { ref, computed } from "vue"
import { Icon } from "@iconify/vue"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { usePersonalityStore } from "@/stores/personalities"
import { TALKATIVENESS_LEVELS, RELEVANCY_LEVELS } from "@/types/models"
import type { Personality } from "@/types/models"
import AvatarCircle from "./AvatarCircle.vue"
import ModelBadge from "./ModelBadge.vue"

const personalityStore = usePersonalityStore()

const showDeleteDialog = ref(false)
const promptExpanded = ref(false)

const emit = defineEmits<{
  edit: [personality: Personality]
}>()

const selected = computed(() => personalityStore.selected)

const talkativenessLabel = computed(() => {
  if (!selected.value) return ""
  // Find closest level for the current value
  const val = selected.value.talkativeness
  const closest = TALKATIVENESS_LEVELS.reduce((prev, curr) =>
    Math.abs(curr.value - val) < Math.abs(prev.value - val) ? curr : prev
  )
  return closest.label
})

const relevancyLabel = computed(() => {
  if (!selected.value) return ""
  const val = selected.value.relevancy ?? 0.5
  const closest = RELEVANCY_LEVELS.reduce((prev, curr) =>
    Math.abs(curr.value - val) < Math.abs(prev.value - val) ? curr : prev
  )
  return closest.label
})

const promptPreview = computed(() => {
  if (!selected.value) return ""
  const text = selected.value.system_prompt_refined || selected.value.system_prompt_raw
  if (!text) return "(No system prompt)"
  if (promptExpanded.value || text.length <= 150) return text
  return text.slice(0, 150) + "..."
})

const canExpandPrompt = computed(() => {
  if (!selected.value) return false
  const text = selected.value.system_prompt_refined || selected.value.system_prompt_raw
  return text ? text.length > 150 : false
})

async function handleDelete() {
  if (!selected.value) return
  await personalityStore.remove(selected.value.id)
  showDeleteDialog.value = false
}
</script>

<template>
  <div class="flex h-full flex-col overflow-hidden">
    <!-- Empty state -->
    <div
      v-if="!selected"
      class="flex h-full flex-col items-center justify-center gap-2 text-muted-foreground"
    >
      <Icon icon="lucide:user-circle" class="h-8 w-8 opacity-40" />
      <p class="text-sm">Select a personality to view details</p>
    </div>

    <!-- Detail content -->
    <div v-else class="flex flex-col gap-4 overflow-auto p-4">
      <!-- Header: avatar, name, badge -->
      <div class="flex items-start gap-3">
        <AvatarCircle :name="selected.name" :color="selected.avatar_color" size="lg" />
        <div class="flex flex-col gap-1 min-w-0">
          <h3 class="text-base font-semibold truncate">{{ selected.name }}</h3>
          <ModelBadge :provider="selected.provider" :model="selected.model" />
        </div>
      </div>

      <!-- System prompt preview -->
      <div class="space-y-1">
        <p class="text-xs font-medium text-muted-foreground uppercase tracking-wider">System Prompt</p>
        <p
          class="text-sm text-foreground/80 whitespace-pre-wrap break-words cursor-pointer"
          @click="canExpandPrompt && (promptExpanded = !promptExpanded)"
        >
          {{ promptPreview }}
        </p>
        <button
          v-if="canExpandPrompt"
          class="text-xs text-primary hover:underline"
          @click="promptExpanded = !promptExpanded"
        >
          {{ promptExpanded ? "Show less" : "Show more" }}
        </button>
      </div>

      <!-- Talkativeness -->
      <div class="space-y-1">
        <p class="text-xs font-medium text-muted-foreground uppercase tracking-wider">Talkativeness</p>
        <div class="flex items-center gap-2">
          <div class="flex gap-0.5">
            <div
              v-for="i in 5"
              :key="i"
              class="h-1.5 w-4 rounded-full"
              :class="(i - 1) * 0.25 <= selected.talkativeness ? 'bg-primary' : 'bg-muted'"
            />
          </div>
          <span class="text-sm">{{ talkativenessLabel }}</span>
        </div>
      </div>

      <!-- Relevancy -->
      <div class="space-y-1">
        <p class="text-xs font-medium text-muted-foreground uppercase tracking-wider">Relevancy</p>
        <div class="flex items-center gap-2">
          <div class="flex gap-0.5">
            <div
              v-for="i in 5"
              :key="i"
              class="h-1.5 w-4 rounded-full"
              :class="(i - 1) * 0.25 <= (selected.relevancy ?? 0.5) ? 'bg-primary' : 'bg-muted'"
            />
          </div>
          <span class="text-sm">{{ relevancyLabel }}</span>
        </div>
      </div>

      <!-- Action buttons -->
      <div class="flex gap-2 pt-2">
        <Button variant="outline" size="sm" @click="emit('edit', selected)">
          <Icon icon="lucide:pencil" class="mr-1.5 h-3.5 w-3.5" />
          Edit
        </Button>
        <Button variant="outline" size="sm" class="text-destructive hover:text-destructive" @click="showDeleteDialog = true">
          <Icon icon="lucide:trash-2" class="mr-1.5 h-3.5 w-3.5" />
          Delete
        </Button>
      </div>
    </div>

    <!-- Delete confirmation dialog -->
    <Dialog v-model:open="showDeleteDialog">
      <DialogContent class="max-w-sm">
        <DialogHeader>
          <DialogTitle>Delete Personality</DialogTitle>
          <DialogDescription>
            Are you sure you want to delete "{{ selected?.name }}"?
            This will remove it from all projects and cannot be undone.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter class="gap-2 sm:gap-0">
          <Button variant="outline" size="sm" @click="showDeleteDialog = false">Cancel</Button>
          <Button variant="destructive" size="sm" @click="handleDelete">Delete</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>
