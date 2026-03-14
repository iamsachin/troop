<script setup lang="ts">
import { ref, computed, nextTick } from "vue"
import { Icon } from "@iconify/vue"
import { useMention } from "@/composables/useMention"
import MentionPopup from "@/components/chat/MentionPopup.vue"
import type { Personality } from "@/types/models"

const props = defineProps<{
  disabled?: boolean
  personalities?: Personality[]
}>()

const emit = defineEmits<{
  send: [content: string]
}>()

const content = ref("")
const textareaRef = ref<HTMLTextAreaElement | null>(null)
const popupRef = ref<InstanceType<typeof MentionPopup> | null>(null)

const canSend = computed(() => content.value.trim().length > 0 && !props.disabled)

const {
  isPopupOpen,
  query,
  selectedIndex,
  detectMention,
  insertMention,
  insertAllMention,
  reconstructMentions,
  clearMentions,
  handlePopupKeydown,
  closePopup,
} = useMention()

/** Personalities filtered by the current mention query. */
const filteredPersonalities = computed(() => {
  if (!props.personalities) return []
  if (!query.value) return props.personalities
  const q = query.value.toLowerCase()
  return props.personalities.filter(p => p.name.toLowerCase().includes(q))
})

function handleKeydown(event: KeyboardEvent) {
  // When popup is open, intercept navigation keys
  if (isPopupOpen.value) {
    const totalItems = popupRef.value?.totalItems ?? 0
    const result = handlePopupKeydown(event, totalItems)
    if (result.handled) {
      event.preventDefault()
      if (result.action === "select") {
        selectCurrentItem()
      }
      return
    }
  }

  // Default: Enter to send (Shift+Enter for newline)
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault()
    send()
  }
}

function selectCurrentItem() {
  // Determine if @all or a personality is selected
  const showAll = !query.value || "all".startsWith(query.value.toLowerCase())
  const allOffset = showAll ? 1 : 0

  if (showAll && selectedIndex.value === 0) {
    handleSelectAll()
  } else {
    const pIdx = selectedIndex.value - allOffset
    const personality = filteredPersonalities.value[pIdx]
    if (personality) handleSelect(personality)
  }
}

function handleInput() {
  const el = textareaRef.value
  if (!el) return
  autoGrow({ target: el } as unknown as Event)
  detectMention(content.value, el.selectionStart)
}

function handleSelect(personality: Personality) {
  const el = textareaRef.value
  if (!el) return
  const { newText, newCursorPos } = insertMention(content.value, el.selectionStart, personality)
  content.value = newText
  nextTick(() => {
    el.focus()
    el.setSelectionRange(newCursorPos, newCursorPos)
  })
}

function handleSelectAll() {
  const el = textareaRef.value
  if (!el) return
  const { newText, newCursorPos } = insertAllMention(content.value, el.selectionStart)
  content.value = newText
  nextTick(() => {
    el.focus()
    el.setSelectionRange(newCursorPos, newCursorPos)
  })
}

function send() {
  const text = content.value.trim()
  if (!text || props.disabled) return
  // Reconstruct @Name back to @[Name](id) format before sending
  const textWithMentions = reconstructMentions(text)
  emit("send", textWithMentions)
  content.value = ""
  clearMentions()
  closePopup()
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

    <div class="relative flex items-end gap-2">
      <!-- Mention popup -->
      <MentionPopup
        ref="popupRef"
        :open="isPopupOpen"
        :query="query"
        :personalities="filteredPersonalities"
        :selected-index="selectedIndex"
        @select="handleSelect"
        @select-all="handleSelectAll"
        @close="closePopup"
      />

      <textarea
        ref="textareaRef"
        v-model="content"
        :disabled="disabled"
        placeholder="Send a message... (@ to mention)"
        rows="1"
        class="flex-1 resize-none rounded-lg border border-border bg-muted/50 px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring disabled:cursor-not-allowed disabled:opacity-50"
        @keydown="handleKeydown"
        @input="handleInput"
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
