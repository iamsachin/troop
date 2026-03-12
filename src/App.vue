<script setup lang="ts">
import { RouterView } from "vue-router"
import { computed } from "vue"
import { useConnectionStore } from "@/stores/connection"
import { useBackendHealth } from "@/composables/useBackendHealth"
import { useTheme } from "@/composables/useTheme"
import AppShell from "@/components/layout/AppShell.vue"
import SplashScreen from "@/components/splash/SplashScreen.vue"
import ErrorScreen from "@/components/splash/ErrorScreen.vue"
import { Toaster } from "@/components/ui/sonner"
import type { ConnectionStatus } from "@/components/layout/StatusDot.vue"

// Initialize theme (applies dark class to html element)
useTheme()

// Start backend health polling
const { start: restartHealthCheck } = useBackendHealth()

const connectionStore = useConnectionStore()

const connectionStatus = computed<ConnectionStatus>(() => {
  if (connectionStore.isConnected) return "connected"
  if (connectionStore.isLoading || connectionStore.isReconnecting) return "connecting"
  return "disconnected"
})

function handleRetry() {
  connectionStore.reset()
  restartHealthCheck()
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

  <!-- Toast notifications -->
  <Toaster position="bottom-right" :theme="'dark'" rich-colors />
</template>
