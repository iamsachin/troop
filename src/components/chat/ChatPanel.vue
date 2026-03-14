<script setup lang="ts">
import { ref, computed, watch, nextTick } from "vue"
import { Icon } from "@iconify/vue"
import { toast } from "vue-sonner"
import { invoke } from "@tauri-apps/api/core"
import { save } from "@tauri-apps/plugin-dialog"
import { useConversationStore } from "@/stores/conversations"
import { useMessageStore } from "@/stores/messages"
import { usePersonalityStore } from "@/stores/personalities"
import { useProjectStore } from "@/stores/projects"
import { useOrchestrationStore } from "@/stores/orchestration"
import { useOrchestration } from "@/composables/useOrchestration"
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
const orchestrationStore = useOrchestrationStore()

const scrollContainerRef = ref<HTMLElement | null>(null)
const { showJumpButton, scrollToBottom, autoScroll, onScroll, scrollToMessage } = useAutoScroll(scrollContainerRef)
const { orchestrate, stopAll, isOrchestrating, urlPreviews, toolCalls } = useOrchestration(scrollContainerRef)

// Enabled project personalities (fetched with enabled flag)
const projectPersonalities = ref<Personality[]>([])
const enabledMap = ref<Map<string, boolean>>(new Map())

const enabledPersonalities = computed(() =>
  projectPersonalities.value.filter(p => enabledMap.value.get(p.id) !== false)
)

const inputDisabled = computed(() => enabledPersonalities.value.length === 0)

// Personalities that are currently streaming (for typing indicators)
const streamingPersonalities = computed(() => {
  return enabledPersonalities.value.filter(p => {
    const status = orchestrationStore.getStatus(p.id)
    return status === "streaming"
  })
})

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
  return personalityStore.personalities.find(p => p.id === personalityId)
    ?? projectPersonalities.value.find(p => p.id === personalityId)
    ?? null
}

// Check if a message is currently streaming
function isMessageStreaming(msg: { id: string; personality_id: string | null }): boolean {
  if (!msg.personality_id) return false
  const placeholderId = messageStore.getStreamingPlaceholderId(msg.personality_id)
  return placeholderId === msg.id
}

// Check if a message is an error message
function isErrorMessage(msg: { content: string; id: string }): boolean {
  return msg.content.startsWith("[Error:") && msg.id.startsWith("streaming-")
}

// --- Send flow ---

async function handleSend(content: string) {
  const projectId = projectStore.currentProjectId
  if (!projectId) {
    toast.error("No project selected")
    return
  }

  if (enabledPersonalities.value.length === 0) {
    toast.error("No enabled personalities in this project")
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

  // 3. Parse @mentions from message content: extract @[Name](id) patterns
  const mentionedIds: string[] = []
  const mentionRegex = /@\[([^\]]+)\]\(([^)]+)\)/g
  let match
  while ((match = mentionRegex.exec(content)) !== null) {
    mentionedIds.push(match[2])
  }

  // 4. Orchestrate all enabled personalities
  await orchestrate(conversationId, content, enabledPersonalities.value, mentionedIds, userMessage.id)

  // 5. Auto-name if new conversation
  if (isNewConversation && conversationId) {
    const firstPersonality = enabledPersonalities.value[0]
    if (firstPersonality) {
      autoNameConversation(conversationId, content, firstPersonality)
    }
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
  orchestrationStore.clear()
}

async function handleRename(id: string, title: string) {
  await conversationStore.rename(id, title)
}

async function handleDelete(id: string) {
  await conversationStore.remove(id)
  if (conversationStore.currentId === null) {
    messageStore.clear()
    orchestrationStore.clear()
  }
}

function handleStop() {
  stopAll()
}

// --- Export conversation as markdown ---

async function handleExport() {
  const conversationId = conversationStore.currentId
  if (!conversationId) {
    toast.error("No conversation to export")
    return
  }
  try {
    const markdown = await invoke<string>("proxy_request", {
      path: `api/conversations/${conversationId}/export`,
    })
    const title = conversationStore.current?.title ?? "conversation"
    const filePath = await save({
      defaultPath: `${title}.md`,
      filters: [{ name: "Markdown", extensions: ["md"] }],
    })
    if (!filePath) return // user cancelled
    await invoke("write_file", { path: filePath, contents: markdown })
    toast.success("Conversation exported")
  } catch (err) {
    toast.error("Export failed: " + err)
  }
}

// --- Edit and regenerate flow ---

async function handleEditAndRegenerate(messageId: string, newContent: string) {
  const conversationId = conversationStore.currentId
  if (!conversationId) return

  const message = messageStore.messages.find(m => m.id === messageId)
  if (!message) return

  // 1. Update the message content on backend + locally
  const updated = await messageStore.updateMessage(conversationId, messageId, newContent)
  if (!updated) return

  // 2. Delete all messages after the edited one (strict sequence -- do NOT parallelize)
  await messageStore.deleteMessagesAfter(conversationId, message.created_at)

  // 3. Parse @mentions from edited content
  const mentionedIds: string[] = []
  const mentionRegex = /@\[([^\]]+)\]\(([^)]+)\)/g
  let match
  while ((match = mentionRegex.exec(newContent)) !== null) {
    mentionedIds.push(match[2])
  }

  // 4. Scroll and orchestrate regeneration
  await nextTick()
  autoScroll()
  await orchestrate(conversationId, newContent, enabledPersonalities.value, mentionedIds, messageId)
}

/** Count messages after a given message index. */
function getMessagesAfterCount(messageIndex: number): number {
  return messageStore.messages.length - 1 - messageIndex
}

/** Check if a user message at the given index is the last user message. */
function getIsLastUserMessage(messageIndex: number): boolean {
  const msgs = messageStore.messages
  for (let i = msgs.length - 1; i >= 0; i--) {
    if (msgs[i].role === "user") {
      return i === messageIndex
    }
  }
  return false
}

// --- Load project personalities ---

async function loadProjectPersonalities() {
  const projectId = projectStore.currentProjectId
  if (!projectId) {
    projectPersonalities.value = []
    enabledMap.value = new Map()
    return
  }
  const result = await personalityStore.fetchForProject(projectId)
  projectPersonalities.value = result
  const newMap = new Map<string, boolean>()
  for (const p of result) {
    const raw = p as any
    newMap.set(p.id, raw.enabled === 1 || raw.enabled === true)
  }
  enabledMap.value = newMap
}

// --- Watchers ---

// Reload when personality toggles change in sidebar
watch(() => personalityStore.toggleVersion, () => {
  loadProjectPersonalities()
})

// Load messages and usage when conversation changes
watch(
  () => conversationStore.currentId,
  async (newId) => {
    if (newId) {
      await messageStore.fetchForConversation(newId)
      await orchestrationStore.loadUsage(newId)
      await nextTick()
      // Scroll to bottom when loading a conversation
      const el = scrollContainerRef.value
      if (el) {
        el.scrollTo({ top: el.scrollHeight, behavior: "instant" })
      }
    } else {
      messageStore.clear()
      orchestrationStore.clear()
    }
  },
)

// Reload project personalities when project changes
watch(() => projectStore.currentProjectId, () => {
  loadProjectPersonalities()
}, { immediate: true })

// Watch for export trigger from keyboard shortcut / command palette
watch(
  () => messageStore.exportTrigger,
  (newVal, oldVal) => {
    if (newVal > oldVal) {
      handleExport()
    }
  },
)

// Watch for scroll-to-message navigation from command palette
watch(
  () => messageStore.scrollToMessageId,
  async (msgId) => {
    if (!msgId) return
    await nextTick()
    scrollToMessage(msgId)
    messageStore.scrollToMessageId = null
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
      @export="handleExport"
    />

    <!-- Message area -->
    <div
      ref="scrollContainerRef"
      class="flex-1 overflow-y-auto"
      @scroll="onScroll"
    >
      <!-- Empty state -->
      <div
        v-if="messageStore.messages.length === 0 && !isOrchestrating"
        class="flex h-full flex-col items-center justify-center gap-3 text-muted-foreground"
      >
        <Icon icon="lucide:message-square" class="h-10 w-10 opacity-40" />
        <p class="text-sm">
          {{ enabledPersonalities.length > 0 ? 'Send a message to start a conversation' : 'Enable personalities in the sidebar to start chatting' }}
        </p>
      </div>

      <!-- Messages -->
      <div v-else class="py-2">
        <template v-for="group in messageGroups" :key="group.date ?? group.messageIndex">
          <DateSeparator
            v-if="group.type === 'date' && group.date"
            :date="group.date"
          />
          <div
            v-else-if="group.type === 'message' && group.messageIndex !== undefined && !(messageStore.messages[group.messageIndex].id.startsWith('streaming-') && !messageStore.messages[group.messageIndex].content)"
            :id="'msg-' + messageStore.messages[group.messageIndex].id"
            class="transition-colors duration-500"
          >
            <ChatMessage
              :message="messageStore.messages[group.messageIndex]"
              :personality="getPersonalityForMessage(messageStore.messages[group.messageIndex].personality_id)"
              :is-streaming="isMessageStreaming(messageStore.messages[group.messageIndex])"
              :is-error="isErrorMessage(messageStore.messages[group.messageIndex])"
              :url-previews="urlPreviews.get(messageStore.messages[group.messageIndex].id)"
              :tool-calls="toolCalls.get(messageStore.messages[group.messageIndex].id)"
              :messages-after-count="getMessagesAfterCount(group.messageIndex)"
              :is-last-user-message="getIsLastUserMessage(group.messageIndex)"
              @stop="handleStop"
              @edit-and-regenerate="handleEditAndRegenerate"
            />
          </div>
        </template>

        <!-- Typing indicators (one per streaming personality) -->
        <TypingIndicator
          v-for="p in streamingPersonalities"
          :key="p.id"
          :personality="p"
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
      :personalities="enabledPersonalities"
      @send="handleSend"
    />
  </div>
</template>

<style scoped>
.message-highlight {
  background-color: hsl(var(--primary) / 0.1);
}
</style>
