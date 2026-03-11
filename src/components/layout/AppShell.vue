<script setup lang="ts">
import Sidebar from "./Sidebar.vue"
import type { ConnectionStatus } from "./StatusDot.vue"

defineProps<{
  connectionStatus: ConnectionStatus
  showReconnectBanner: boolean
}>()
</script>

<template>
  <div class="flex h-screen w-screen overflow-hidden bg-background">
    <Sidebar :connection-status="connectionStatus" />

    <main class="flex flex-1 flex-col overflow-hidden">
      <!-- Reconnecting banner -->
      <div
        v-if="showReconnectBanner"
        class="flex items-center justify-center gap-2 bg-amber-500/10 border-b border-amber-500/20 px-4 py-2 text-sm text-amber-400"
      >
        <span class="inline-block h-2 w-2 animate-pulse rounded-full bg-amber-500" />
        Connection lost, reconnecting...
      </div>

      <!-- Content area -->
      <div class="flex-1 overflow-auto">
        <slot />
      </div>
    </main>
  </div>
</template>
