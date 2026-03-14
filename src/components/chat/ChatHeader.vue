<script setup lang="ts">
import { ref, watch, nextTick } from "vue"
import { Icon } from "@iconify/vue"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import type { Conversation } from "@/types/models"

const props = defineProps<{
  currentConversation: Conversation | null
  conversations: Conversation[]
}>()

const emit = defineEmits<{
  switch: [id: string]
  new: []
  rename: [id: string, title: string]
  delete: [id: string]
  export: []
}>()

// Inline rename state
const isRenaming = ref(false)
const renameValue = ref("")
const renameInputRef = ref<HTMLInputElement | null>(null)

// Delete confirmation dialog
const showDeleteDialog = ref(false)
const deleteTargetId = ref<string | null>(null)

const displayTitle = ref("")

watch(
  () => props.currentConversation?.title,
  (title) => {
    displayTitle.value = title ?? "New Conversation"
  },
  { immediate: true },
)

function startRename() {
  if (!props.currentConversation) return
  isRenaming.value = true
  renameValue.value = props.currentConversation.title
  nextTick(() => {
    renameInputRef.value?.focus()
    renameInputRef.value?.select()
  })
}

function finishRename() {
  if (!props.currentConversation) return
  const trimmed = renameValue.value.trim()
  if (trimmed && trimmed !== props.currentConversation.title) {
    emit("rename", props.currentConversation.id, trimmed)
  }
  isRenaming.value = false
}

function cancelRename() {
  isRenaming.value = false
}

function handleRenameKeydown(event: KeyboardEvent) {
  if (event.key === "Enter") {
    event.preventDefault()
    finishRename()
  } else if (event.key === "Escape") {
    cancelRename()
  }
}

function confirmDelete(id: string) {
  deleteTargetId.value = id
  showDeleteDialog.value = true
}

function executeDelete() {
  if (deleteTargetId.value) {
    emit("delete", deleteTargetId.value)
  }
  showDeleteDialog.value = false
  deleteTargetId.value = null
}
</script>

<template>
  <div class="flex h-12 items-center border-b border-border px-4">
    <div class="flex flex-1 items-center gap-2">
      <!-- Conversation title / rename input -->
      <template v-if="isRenaming">
        <input
          ref="renameInputRef"
          v-model="renameValue"
          class="h-7 rounded border border-border bg-muted px-2 text-sm text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
          @blur="finishRename"
          @keydown="handleRenameKeydown"
        />
      </template>
      <template v-else>
        <DropdownMenu>
          <DropdownMenuTrigger class="flex items-center gap-1 text-sm font-medium text-foreground hover:text-foreground/80 focus:outline-none">
            <span
              class="max-w-[300px] truncate"
              @dblclick="startRename"
            >
              {{ displayTitle }}
            </span>
            <Icon icon="lucide:chevron-down" class="h-3.5 w-3.5 text-muted-foreground" />
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" class="w-64">
            <DropdownMenuItem
              v-for="conv in conversations"
              :key="conv.id"
              class="flex items-center justify-between"
              @click="emit('switch', conv.id)"
            >
              <span class="truncate">{{ conv.title }}</span>
              <button
                class="ml-2 shrink-0 rounded p-0.5 text-muted-foreground opacity-0 transition-opacity hover:text-destructive group-hover:opacity-100"
                @click.stop="confirmDelete(conv.id)"
              >
                <Icon icon="lucide:trash-2" class="h-3.5 w-3.5" />
              </button>
            </DropdownMenuItem>
            <DropdownMenuSeparator v-if="conversations.length > 0" />
            <DropdownMenuItem @click="emit('new')">
              <Icon icon="lucide:plus" class="mr-2 h-4 w-4" />
              New conversation
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </template>
    </div>

    <!-- Actions -->
    <div class="flex items-center gap-1">
      <button
        v-if="currentConversation"
        class="flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        title="Export (Cmd+E)"
        @click="emit('export')"
      >
        <Icon icon="lucide:download" class="h-4 w-4" />
      </button>
      <button
        class="flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        title="New conversation"
        @click="emit('new')"
      >
        <Icon icon="lucide:plus" class="h-4 w-4" />
      </button>
    </div>

    <!-- Delete confirmation dialog -->
    <Dialog v-model:open="showDeleteDialog">
      <DialogContent class="sm:max-w-[400px]">
        <DialogHeader>
          <DialogTitle>Delete conversation</DialogTitle>
          <DialogDescription>
            Delete this conversation? This can't be undone.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" @click="showDeleteDialog = false">Cancel</Button>
          <Button variant="destructive" @click="executeDelete">Delete</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>
