<script setup lang="ts">
import { ref, computed, watch, nextTick } from "vue"
import { Icon } from "@iconify/vue"
import { toast } from "vue-sonner"
import { invoke } from "@tauri-apps/api/core"
import { useConversationStore } from "@/stores/conversations"
import { useMessageStore } from "@/stores/messages"
import { usePersonalityStore } from "@/stores/personalities"
import { useProjectStore } from "@/stores/projects"
import { useStreaming, type StreamPayload } from "@/composables/useStreaming"
import { useAutoScroll } from "@/composables/useAutoScroll"
import { getKey } from "@/composables/useApiKeys"
import ChatHeader from "@/components/chat/ChatHeader.vue"
import ChatMessage from "@/components/chat/ChatMessage.vue"
import ChatInput from "@/components/chat/ChatInput.vue"
import TypingIndicator from "@/components/chat/TypingIndicator.vue"
import DateSeparator from "@/components/chat/DateSeparator.vue"
import type { Personality } from "@/types/models"

const conversationStore = useConversationStore()
const messageStore = useMessageStore()
const personalityStore = usePersonalityStore()
const projectStore = useProjectStore()
const { isStreaming, streamChat, stopStreaming } = useStreaming()

const scrollContainerRef = ref<HTMLElement | null>(null)
const { showJumpButton, scrollToBottom, autoScroll, onScroll } = useAutoScroll(scrollContainerRef)

// Track whether we're waiting for the first token (show typing indicator)
const waitingForFirstToken = ref(false)

// The personality for the current conversation (or selected personality for new)
const activePersonality = computed<Personality | null>(() => {
  return personalityStore.selected
})

const inputDisabled = computed(() => !activePersonality.value)

// Group messages by date for DateSeparator insertion
interface MessageGroup {
  type: "date" | "message"
  date?: string
  messageIndex?: number
}

const messageGroups = computed<MessageGroup[]>(() => {
  const groups: MessageGroup[] = []
  let lastDate = ""

  messageStore.messages.forEach((msg, idx) => {
    const msgDate = msg.created_at.split("T")[0]
    if (msgDate !== lastDate) {
      groups.push({ type: "date", date: msg.created_at })
      lastDate = msgDate
    }
    groups.push({ type: "message", messageIndex: idx })
  })

  return groups
})

// Get personality for a message
function getPersonalityForMessage(personalityId: string | null): Personality | null {
  if (!personalityId) return null
  return personalityStore.personalities.find(p => p.id === personalityId) ?? null
}

// --- Send flow ---

async function handleSend(content: string) {
  const personality = activePersonality.value
  if (!personality) return

  const projectId = projectStore.currentProjectId
  if (!projectId) {
    toast.error("No project selected")
    return
  }

  // 1. Get or create conversation
  let conversationId = conversationStore.currentId
  let isNewConversation = false

  if (!conversationId) {
    const created = await conversationStore.create(projectId)
    if (!created) return
    conversationId = created.id
    conversationStore.switchTo(conversationId)
    isNewConversation = true
  }

  // 2. Add user message to backend + local store
  const userMessage = await messageStore.addUserMessage(conversationId, content)
  if (!userMessage) return

  // Scroll to show user message
  await nextTick()
  autoScroll()

  // 3. Get API key
  const apiKey = await getKey(personality.provider)
  if (!apiKey) {
    toast.error(`No ${personality.provider} API key configured. Add one in Settings.`)
    return
  }

  // 4. Create streaming placeholder
  const placeholderId = messageStore.createStreamingPlaceholder(conversationId, personality.id)
  waitingForFirstToken.value = true

  await nextTick()
  autoScroll()

  // 5. Build history (last 50 messages, excluding the placeholder)
  const history = messageStore.messages
    .filter(m => m.id !== placeholderId)
    .slice(-50)
    .map(m => ({ role: m.role, content: m.content }))

  // 6. Build payload with talkativeness-aware system prompt
  const basePrompt = personality.system_prompt_refined ?? personality.system_prompt_raw
  const talkativeness = personality.talkativeness ?? 0.5
  let toneGuide = ""
  if (talkativeness <= 0.3) {
    toneGuide = "\n\nKeep responses very brief — 1-2 sentences max. Be direct and concise."
  } else if (talkativeness <= 0.6) {
    toneGuide = "\n\nRespond conversationally, like a colleague in a discussion. Keep answers focused — a short paragraph at most. Avoid long lists or exhaustive explanations. Ask follow-up questions to keep the conversation flowing naturally."
  } else {
    toneGuide = "\n\nRespond naturally and conversationally, like a knowledgeable colleague. Give thorough but readable answers — use short paragraphs, not giant walls of text. Break up ideas and engage with follow-up thoughts rather than dumping everything at once."
  }
  const systemPrompt = basePrompt + toneGuide
  const payload: StreamPayload = {
    conversation_id: conversationId,
    message_content: content,
    personality_id: personality.id,
    provider: personality.provider,
    model: personality.model,
    system_prompt: systemPrompt,
    api_key: apiKey,
    history,
  }

  // 7. Stream
  let fullContent = ""

  await streamChat(
    payload,
    // onDelta
    (token: string) => {
      waitingForFirstToken.value = false
      fullContent += token
      messageStore.appendStreamingToken(placeholderId, token)
      autoScroll()
    },
    // onDone
    async () => {
      waitingForFirstToken.value = false
      // Save final message to backend
      const saved = await messageStore.addAssistantMessage(
        conversationId!,
        personality.id,
        fullContent,
      )
      if (saved) {
        messageStore.finalizeMessage(placeholderId, saved)
      } else {
        messageStore.clearStreaming()
      }
    },
    // onError
    (error: Error) => {
      waitingForFirstToken.value = false
      toast.error(`Streaming error: ${error.message}`)
      // Remove the placeholder message
      const idx = messageStore.messages.findIndex(m => m.id === placeholderId)
      if (idx !== -1) {
        messageStore.messages.splice(idx, 1)
      }
      messageStore.clearStreaming()
    },
  )

  // 8. Auto-name if new conversation
  if (isNewConversation && conversationId) {
    autoNameConversation(conversationId, content, personality)
  }
}

// --- Auto-naming (fire-and-forget) ---

async function autoNameConversation(
  conversationId: string,
  firstMessage: string,
  personality: Personality,
) {
  try {
    const apiKey = await getKey(personality.provider)
    if (!apiKey) return

    const response = await invoke<string>("proxy_request", {
      path: "api/chat/name",
      body: JSON.stringify({
        message: firstMessage,
        provider: personality.provider,
        api_key: apiKey,
      }),
    })
    const { title } = JSON.parse(response) as { title: string }
    if (title && title !== "New Conversation") {
      await conversationStore.rename(conversationId, title)
    }
  } catch {
    // Auto-naming is best-effort, don't bother the user
  }
}

// --- Conversation management ---

function handleSwitch(id: string) {
  conversationStore.switchTo(id)
}

function handleNew() {
  conversationStore.switchTo(null)
  messageStore.clear()
}

async function handleRename(id: string, title: string) {
  await conversationStore.rename(id, title)
}

async function handleDelete(id: string) {
  await conversationStore.remove(id)
  if (conversationStore.currentId === null) {
    messageStore.clear()
  }
}

function handleStop() {
  stopStreaming()
  waitingForFirstToken.value = false
}

// --- Watchers ---

// Load messages when conversation changes
watch(
  () => conversationStore.currentId,
  async (newId) => {
    if (newId) {
      await messageStore.fetchForConversation(newId)
      await nextTick()
      // Scroll to bottom when loading a conversation
      const el = scrollContainerRef.value
      if (el) {
        el.scrollTo({ top: el.scrollHeight, behavior: "instant" })
      }
    } else {
      messageStore.clear()
    }
  },
)
</script>

<template>
  <div class="flex h-full flex-col">
    <!-- Header -->
    <ChatHeader
      :current-conversation="conversationStore.current"
      :conversations="conversationStore.conversations"
      @switch="handleSwitch"
      @new="handleNew"
      @rename="handleRename"
      @delete="handleDelete"
    />

    <!-- Message area -->
    <div
      ref="scrollContainerRef"
      class="flex-1 overflow-y-auto"
      @scroll="onScroll"
    >
      <!-- Empty state -->
      <div
        v-if="messageStore.messages.length === 0 && !isStreaming"
        class="flex h-full flex-col items-center justify-center gap-3 text-muted-foreground"
      >
        <Icon icon="lucide:message-square" class="h-10 w-10 opacity-40" />
        <p class="text-sm">
          {{ activePersonality ? 'Send a message to start a conversation' : 'Select a personality to start chatting' }}
        </p>
      </div>

      <!-- Messages -->
      <div v-else class="py-2">
        <template v-for="group in messageGroups" :key="group.date ?? group.messageIndex">
          <DateSeparator
            v-if="group.type === 'date' && group.date"
            :date="group.date"
          />
          <ChatMessage
            v-else-if="group.type === 'message' && group.messageIndex !== undefined && !(messageStore.messages[group.messageIndex].id === messageStore.streamingMessageId && !messageStore.messages[group.messageIndex].content)"
            :message="messageStore.messages[group.messageIndex]"
            :personality="getPersonalityForMessage(messageStore.messages[group.messageIndex].personality_id)"
            :is-streaming="messageStore.messages[group.messageIndex].id === messageStore.streamingMessageId"
            @stop="handleStop"
          />
        </template>

        <!-- Typing indicator (before first token) -->
        <TypingIndicator
          v-if="waitingForFirstToken && activePersonality"
          :personality="activePersonality"
        />
      </div>
    </div>

    <!-- Jump to bottom button -->
    <div class="relative">
      <Transition
        enter-active-class="transition-all duration-200 ease-out"
        enter-from-class="translate-y-2 opacity-0"
        enter-to-class="translate-y-0 opacity-100"
        leave-active-class="transition-all duration-150 ease-in"
        leave-from-class="translate-y-0 opacity-100"
        leave-to-class="translate-y-2 opacity-0"
      >
        <button
          v-if="showJumpButton"
          class="absolute -top-12 left-1/2 z-10 flex -translate-x-1/2 items-center gap-1 rounded-full border border-border bg-background px-3 py-1.5 text-xs text-muted-foreground shadow-md transition-colors hover:bg-muted hover:text-foreground"
          @click="scrollToBottom()"
        >
          <Icon icon="lucide:arrow-down" class="h-3.5 w-3.5" />
          Jump to bottom
        </button>
      </Transition>
    </div>

    <!-- Input area -->
    <ChatInput
      :disabled="inputDisabled"
      @send="handleSend"
    />
  </div>
</template>
