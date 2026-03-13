<script setup lang="ts">
import { computed, ref } from "vue"
import { Icon } from "@iconify/vue"
import { Button } from "@/components/ui/button"
import MarkdownRenderer from "@/components/chat/MarkdownRenderer.vue"
import type { KnowledgeAttachment } from "@/types/models"

const props = defineProps<{
  attachment: KnowledgeAttachment
}>()

const emit = defineEmits<{
  delete: [id: string]
  refresh: [id: string]
}>()

const confirmingDelete = ref(false)
const refreshing = ref(false)
const expanded = ref(false)
const viewMode = ref<"rendered" | "raw">("rendered")

const typeIcon = computed(() => {
  switch (props.attachment.type) {
    case "file": return "lucide:file-text"
    case "url": return "lucide:link"
    case "text": return "lucide:text"
    default: return "lucide:file"
  }
})

const contentPreview = computed(() => {
  const lines = props.attachment.content.split("\n").filter((l) => l.trim())
  return lines.slice(0, 3).join("\n")
})

const sizeLabel = computed(() => {
  const words = props.attachment.content.split(/\s+/).filter((w) => w).length
  if (words > 0) return `${words} words`
  return `${props.attachment.content_size} chars`
})

const lastFetched = computed(() => {
  if (!props.attachment.last_fetched_at) return null
  const d = new Date(props.attachment.last_fetched_at)
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })
})

function handleDelete() {
  if (!confirmingDelete.value) {
    confirmingDelete.value = true
    setTimeout(() => { confirmingDelete.value = false }, 3000)
    return
  }
  emit("delete", props.attachment.id)
  confirmingDelete.value = false
}

async function handleRefresh() {
  refreshing.value = true
  emit("refresh", props.attachment.id)
  // Parent handles the actual refresh; reset after a delay
  setTimeout(() => { refreshing.value = false }, 2000)
}
</script>

<template>
  <div class="flex items-start gap-3 overflow-hidden rounded-lg border border-border bg-card p-3">
    <!-- Type icon -->
    <div class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-muted">
      <Icon :icon="typeIcon" class="h-4 w-4 text-muted-foreground" />
    </div>

    <!-- Content -->
    <div class="min-w-0 flex-1">
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0">
          <p class="truncate text-sm font-medium text-foreground">{{ attachment.name }}</p>
          <p class="text-xs text-muted-foreground">{{ sizeLabel }}</p>
        </div>
        <div class="flex shrink-0 items-center gap-1">
          <!-- Refresh button (URL only) -->
          <Button
            v-if="attachment.type === 'url'"
            variant="ghost"
            size="icon"
            class="h-7 w-7"
            :disabled="refreshing"
            @click="handleRefresh"
          >
            <Icon
              icon="lucide:refresh-cw"
              class="h-3.5 w-3.5"
              :class="refreshing ? 'animate-spin' : ''"
            />
          </Button>
          <!-- Delete button -->
          <Button
            variant="ghost"
            size="icon"
            class="h-7 w-7"
            :class="confirmingDelete ? 'text-red-500 hover:text-red-600' : ''"
            @click="handleDelete"
          >
            <Icon :icon="confirmingDelete ? 'lucide:check' : 'lucide:trash-2'" class="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      <!-- Content preview / full -->
      <div class="mt-1.5">
        <div v-if="!expanded" class="cursor-pointer" @click="expanded = true">
          <p class="line-clamp-3 whitespace-pre-wrap break-words text-xs text-muted-foreground">{{ contentPreview }}</p>
        </div>
        <div v-else class="max-h-64 overflow-y-auto">
          <div v-if="viewMode === 'rendered'" class="text-xs text-muted-foreground">
            <MarkdownRenderer :content="attachment.content" />
          </div>
          <pre v-else class="whitespace-pre-wrap break-all text-xs text-muted-foreground">{{ attachment.content }}</pre>
        </div>
        <div class="mt-1 flex items-center gap-2">
          <button class="text-xs text-primary/70 hover:text-primary" @click="expanded = !expanded">
            {{ expanded ? "Show less" : "Show more" }}
          </button>
          <template v-if="expanded">
            <span class="text-xs text-muted-foreground/40">|</span>
            <button class="text-xs text-primary/70 hover:text-primary" @click="viewMode = viewMode === 'rendered' ? 'raw' : 'rendered'">
              {{ viewMode === 'rendered' ? 'Raw' : 'Rendered' }}
            </button>
          </template>
        </div>
      </div>

      <!-- Last fetched (URL only) -->
      <p v-if="attachment.type === 'url' && lastFetched" class="mt-1 text-xs text-muted-foreground/70">
        Last fetched: {{ lastFetched }}
      </p>
    </div>
  </div>
</template>
