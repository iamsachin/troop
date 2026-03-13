<script setup lang="ts">
import { ref, computed } from "vue"
import { Icon } from "@iconify/vue"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import type { UrlPreview } from "@/types/models"

const props = defineProps<{
  previews: UrlPreview[]
}>()

const isOpen = ref(false)

const label = computed(() => {
  const count = props.previews.length
  return `${count} link${count !== 1 ? "s" : ""} fetched`
})
</script>

<template>
  <Collapsible v-model:open="isOpen" class="ml-11 mt-1">
    <CollapsibleTrigger class="flex items-center gap-2 rounded-md bg-muted/40 px-3 py-1.5 text-xs text-muted-foreground transition-colors hover:bg-muted">
      <Icon icon="lucide:link" class="h-3.5 w-3.5 shrink-0" />
      <span>{{ label }}</span>
      <Icon
        icon="lucide:chevron-down"
        class="h-3.5 w-3.5 shrink-0 transition-transform"
        :class="isOpen ? 'rotate-180' : ''"
      />
    </CollapsibleTrigger>

    <CollapsibleContent class="mt-1 space-y-2 rounded-md border border-border bg-card/50 p-3">
      <div
        v-for="(preview, idx) in previews"
        :key="idx"
        class="space-y-0.5"
        :class="idx > 0 ? 'border-t border-border pt-2' : ''"
      >
        <template v-if="preview.error">
          <p class="text-xs text-red-400">Failed to fetch</p>
          <p class="truncate text-xs text-muted-foreground">{{ preview.url }}</p>
        </template>
        <template v-else>
          <p class="text-xs font-medium text-foreground">{{ preview.title }}</p>
          <p class="truncate text-xs text-muted-foreground/70">{{ preview.url }}</p>
          <p class="mt-0.5 line-clamp-3 text-xs text-muted-foreground">{{ preview.preview }}</p>
        </template>
      </div>
    </CollapsibleContent>
  </Collapsible>
</template>
