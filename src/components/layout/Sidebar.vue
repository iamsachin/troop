<script setup lang="ts">
import { RouterLink, useRoute } from "vue-router"
import { Icon } from "@iconify/vue"
import StatusDot from "./StatusDot.vue"
import type { ConnectionStatus } from "./StatusDot.vue"
import ProjectSwitcher from "@/components/project/ProjectSwitcher.vue"

defineProps<{
  connectionStatus: ConnectionStatus
}>()

const route = useRoute()

const navItems = [
  { to: "/", label: "Home", icon: "lucide:layout-dashboard" },
  { to: "/settings", label: "Settings", icon: "lucide:settings" },
]

function isActive(path: string) {
  return route.path === path
}
</script>

<template>
  <aside class="flex flex-col h-full w-56 border-r border-border bg-sidebar text-sidebar-foreground">
    <!-- App name -->
    <div class="flex items-center gap-2 px-4 py-5">
      <span class="text-lg font-semibold tracking-tight">Troop</span>
    </div>

    <!-- Project switcher -->
    <ProjectSwitcher />

    <!-- Navigation -->
    <nav class="flex-1 px-2 space-y-0.5">
      <RouterLink
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors"
        :class="[
          isActive(item.to)
            ? 'bg-sidebar-accent text-sidebar-accent-foreground'
            : 'text-muted-foreground hover:bg-sidebar-accent/50 hover:text-sidebar-accent-foreground',
        ]"
      >
        <Icon :icon="item.icon" class="h-4 w-4" />
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>

    <!-- Status dot at bottom -->
    <div class="border-t border-border px-2 py-2">
      <StatusDot :status="connectionStatus" />
    </div>
  </aside>
</template>
