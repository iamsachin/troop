<script setup lang="ts">
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { computed } from "vue"

export type ConnectionStatus = "connected" | "disconnected" | "connecting"

const props = defineProps<{
  status: ConnectionStatus
}>()

const statusColor = computed(() => {
  switch (props.status) {
    case "connected":
      return "bg-emerald-500"
    case "disconnected":
      return "bg-red-500"
    case "connecting":
      return "bg-amber-500 animate-pulse"
  }
})

const statusText = computed(() => {
  switch (props.status) {
    case "connected":
      return "Backend connected"
    case "disconnected":
      return "Backend disconnected"
    case "connecting":
      return "Connecting to backend..."
  }
})
</script>

<template>
  <TooltipProvider>
    <Tooltip>
      <TooltipTrigger as-child>
        <div class="flex items-center gap-2 px-2 py-1.5">
          <span
            class="inline-block h-2 w-2 rounded-full"
            :class="statusColor"
          />
          <span class="text-xs text-muted-foreground">{{ statusText }}</span>
        </div>
      </TooltipTrigger>
      <TooltipContent side="right">
        <p>{{ statusText }}</p>
      </TooltipContent>
    </Tooltip>
  </TooltipProvider>
</template>
