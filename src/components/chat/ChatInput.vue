<script setup lang="ts">
import { ref, computed } from "vue"
import { Icon } from "@iconify/vue"

const props = defineProps<{
  disabled?: boolean
}>()

const emit = defineEmits<{
  send: [content: string]
}>()

const content = ref("")
const textareaRef = ref<HTMLTextAreaElement | null>(null)

const canSend = computed(() => content.value.trim().length > 0 && !props.disabled)

function handleKeydown(event: KeyboardEvent) {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault()
    send()
  }
}

function send() {
  const text = content.value.trim()
  if (!text || props.disabled) return
  emit("send", text)
  content.value = ""
  // Reset textarea height
  if (textareaRef.value) {
    textareaRef.value.style.height = "auto"
  }
}

function autoGrow(event: Event) {
  const el = event.target as HTMLTextAreaElement
  el.style.height = "auto"
  // Max 6 lines (~144px at 24px line height)
  el.style.height = Math.min(el.scrollHeight, 144) + "px"
}
</script>

<template>
  <div class="border-t border-border bg-background px-4 py-3">
    <!-- Disabled helper text -->
    <p v-if="disabled" class="mb-2 text-center text-xs text-muted-foreground">
      Select a personality to start chatting
    </p>

    <div class="flex items-end gap-2">
      <textarea
        ref="textareaRef"
        v-model="content"
        :disabled="disabled"
        placeholder="Send a message..."
        rows="1"
        class="flex-1 resize-none rounded-lg border border-border bg-muted/50 px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring disabled:cursor-not-allowed disabled:opacity-50"
        @keydown="handleKeydown"
        @input="autoGrow"
      />
      <button
        :disabled="!canSend"
        class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
        @click="send"
      >
        <Icon icon="lucide:arrow-up" class="h-4 w-4" />
      </button>
    </div>
  </div>
</template>
