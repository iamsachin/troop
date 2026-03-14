<script setup lang="ts">
import { RouterView, useRouter } from "vue-router"
import { computed, ref } from "vue"
import { toast } from "vue-sonner"
import { useConnectionStore } from "@/stores/connection"
import { useConversationStore } from "@/stores/conversations"
import { useMessageStore } from "@/stores/messages"
import { useProjectStore } from "@/stores/projects"
import { useBackendHealth } from "@/composables/useBackendHealth"
import { useTheme } from "@/composables/useTheme"
import { useKeyboardShortcuts } from "@/composables/useKeyboardShortcuts"
import AppShell from "@/components/layout/AppShell.vue"
import SplashScreen from "@/components/splash/SplashScreen.vue"
import ErrorScreen from "@/components/splash/ErrorScreen.vue"
import CommandPalette from "@/components/command/CommandPalette.vue"
import { Toaster } from "@/components/ui/sonner"
import type { ConnectionStatus } from "@/components/layout/StatusDot.vue"

// Initialize theme (applies dark class to html element)
useTheme()

// Start backend health polling
const { start: restartHealthCheck } = useBackendHealth()

const router = useRouter()
const connectionStore = useConnectionStore()
const conversationStore = useConversationStore()
const messageStore = useMessageStore()
const projectStore = useProjectStore()

const commandPaletteOpen = ref(false)

// Delete confirmation state
const showDeleteConfirm = ref(false)

const connectionStatus = computed<ConnectionStatus>(() => {
  if (connectionStore.isConnected) return "connected"
  if (connectionStore.isLoading || connectionStore.isReconnecting) return "connecting"
  return "disconnected"
})

function handleRetry() {
  connectionStore.reset()
  restartHealthCheck()
}

// --- Keyboard shortcut handlers ---

const { isMac } = useKeyboardShortcuts({
  onCommandPalette: () => {
    commandPaletteOpen.value = !commandPaletteOpen.value
  },
  onNewConversation: () => {
    conversationStore.switchTo(null)
    messageStore.clear()
  },
  onExport: () => {
    // Export is handled by ChatPanel -- we emit a custom event that ChatPanel watches
    // Using a reactive flag approach
    triggerExport()
  },
  onDeleteConversation: () => {
    if (!conversationStore.currentId) return
    handleDeleteCurrentConversation()
  },
})

function triggerExport() {
  messageStore.exportTrigger++
}

async function handleDeleteCurrentConversation() {
  const id = conversationStore.currentId
  if (!id) return
  // Simple confirmation via window.confirm since we're in a keyboard shortcut
  if (!window.confirm("Delete this conversation? This cannot be undone.")) return
  await conversationStore.remove(id)
  if (conversationStore.currentId === null) {
    messageStore.clear()
  }
}

// --- Command palette event handlers ---

function handlePaletteNew() {
  conversationStore.switchTo(null)
  messageStore.clear()
}

function handlePaletteExport() {
  triggerExport()
}

function handlePaletteDelete() {
  handleDeleteCurrentConversation()
}

function handlePaletteSettings() {
  router.push("/settings")
}

async function handlePaletteNavigate(conversationId: string, messageId: string) {
  // Switch to the conversation first
  if (conversationStore.currentId !== conversationId) {
    conversationStore.switchTo(conversationId)
    // Wait for messages to load
    await messageStore.fetchForConversation(conversationId)
  }
  // Set scroll target
  messageStore.scrollToMessageId = messageId
}
</script>

<template>
  <!-- Loading: backend starting up -->
  <SplashScreen v-if="connectionStore.isLoading && !connectionStore.error" />

  <!-- Error: backend failed to start -->
  <ErrorScreen
    v-else-if="connectionStore.error"
    :error-message="connectionStore.error"
    @retry="handleRetry"
    @view-logs="() => {/* placeholder */}"
  />

  <!-- Connected (or reconnecting with non-blocking banner) -->
  <AppShell
    v-else
    :connection-status="connectionStatus"
    :show-reconnect-banner="connectionStore.isReconnecting"
  >
    <RouterView />
  </AppShell>

  <!-- Command palette -->
  <CommandPalette
    v-model:open="commandPaletteOpen"
    :is-mac="isMac"
    @new="handlePaletteNew"
    @export="handlePaletteExport"
    @delete="handlePaletteDelete"
    @settings="handlePaletteSettings"
    @navigate="handlePaletteNavigate"
  />

  <!-- Toast notifications -->
  <Toaster position="bottom-right" :theme="'dark'" rich-colors />
</template>
