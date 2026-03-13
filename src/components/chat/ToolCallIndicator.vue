<script setup lang="ts">
import { ref } from "vue"
import { Icon } from "@iconify/vue"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import type { ToolCallEvent } from "@/types/models"

defineProps<{
  toolCalls: ToolCallEvent[]
}>()

const openStates = ref<Record<number, boolean>>({})

function toggle(index: number) {
  openStates.value[index] = !openStates.value[index]
}

function briefInput(input: Record<string, unknown>): string {
  const entries = Object.entries(input)
  if (entries.length === 0) return ""
  const first = entries[0]
  const val = typeof first[1] === "string"
    ? first[1].length > 40 ? first[1].slice(0, 40) + "..." : first[1]
    : JSON.stringify(first[1]).slice(0, 40)
  return val
}
</script>

<template>
  <div class="space-y-1 py-1">
    <Collapsible
      v-for="(call, index) in toolCalls"
      :key="index"
      :open="openStates[index] ?? false"
      @update:open="toggle(index)"
    >
      <CollapsibleTrigger class="flex w-full items-center gap-2 rounded-md border-l-2 border-primary/40 bg-muted/50 px-3 py-1.5 text-left text-xs transition-colors hover:bg-muted">
        <!-- Status icon -->
        <Icon
          v-if="call.status === 'calling'"
          icon="lucide:loader-2"
          class="h-3.5 w-3.5 shrink-0 animate-spin text-primary"
        />
        <Icon
          v-else-if="call.status === 'error'"
          icon="lucide:alert-circle"
          class="h-3.5 w-3.5 shrink-0 text-red-500"
        />
        <Icon
          v-else
          icon="lucide:wrench"
          class="h-3.5 w-3.5 shrink-0 text-muted-foreground"
        />

        <span class="min-w-0 flex-1 truncate" :class="call.status === 'error' ? 'text-red-400' : 'text-muted-foreground'">
          Used: {{ call.tool_name }}(<span class="opacity-70">{{ briefInput(call.tool_input) }}</span>)
        </span>

        <Icon
          icon="lucide:chevron-down"
          class="h-3.5 w-3.5 shrink-0 text-muted-foreground transition-transform"
          :class="openStates[index] ? 'rotate-180' : ''"
        />
      </CollapsibleTrigger>

      <CollapsibleContent class="border-l-2 border-primary/20 bg-muted/30 px-3 py-2">
        <!-- Input -->
        <div class="mb-2">
          <p class="mb-0.5 text-[10px] font-medium uppercase tracking-wider text-muted-foreground">Input</p>
          <pre class="overflow-x-auto whitespace-pre-wrap text-xs text-foreground/80">{{ JSON.stringify(call.tool_input, null, 2) }}</pre>
        </div>
        <!-- Result -->
        <div v-if="call.result_preview">
          <p class="mb-0.5 text-[10px] font-medium uppercase tracking-wider text-muted-foreground">Result</p>
          <pre class="overflow-x-auto whitespace-pre-wrap text-xs text-foreground/80">{{ call.result_preview }}</pre>
        </div>
        <p v-else-if="call.status === 'calling'" class="text-xs italic text-muted-foreground">Waiting for result...</p>
      </CollapsibleContent>
    </Collapsible>
  </div>
</template>
