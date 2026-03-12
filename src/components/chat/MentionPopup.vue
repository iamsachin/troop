<script setup lang="ts">
import { computed } from "vue"
import AvatarCircle from "@/components/personality/AvatarCircle.vue"
import type { Personality } from "@/types/models"

const props = defineProps<{
  open: boolean
  query: string
  personalities: Personality[]
  selectedIndex: number
}>()

const emit = defineEmits<{
  select: [personality: Personality]
  "select-all": []
  close: []
}>()

/** Items: @all first, then personalities filtered by query. */
const filteredPersonalities = computed(() => {
  if (!props.query) return props.personalities
  const q = props.query.toLowerCase()
  return props.personalities.filter(p =>
    p.name.toLowerCase().includes(q),
  )
})

/** Whether the @all entry matches the current query. */
const showAll = computed(() => {
  if (!props.query) return true
  return "all".includes(props.query.toLowerCase())
})

/** Total visible items (@all + filtered personalities). */
const totalItems = computed(() =>
  (showAll.value ? 1 : 0) + filteredPersonalities.value.length,
)

function handleClick(index: number) {
  if (showAll.value && index === 0) {
    emit("select-all")
  } else {
    const pIdx = showAll.value ? index - 1 : index
    const personality = filteredPersonalities.value[pIdx]
    if (personality) emit("select", personality)
  }
}

defineExpose({ totalItems })
</script>

<template>
  <div
    v-if="open && totalItems > 0"
    class="absolute bottom-full left-0 z-50 mb-1 max-h-48 w-64 overflow-y-auto rounded-lg border border-border bg-popover shadow-lg"
  >
    <!-- @all entry -->
    <button
      v-if="showAll"
      class="flex w-full items-center gap-2 px-3 py-2 text-left text-sm transition-colors"
      :class="selectedIndex === 0 ? 'bg-accent text-accent-foreground' : 'text-popover-foreground hover:bg-muted'"
      @click="emit('select-all')"
      @mousedown.prevent
    >
      <div
        class="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-[10px] font-medium text-primary-foreground"
      >
        @
      </div>
      <div class="min-w-0 flex-1">
        <span class="font-medium">@all</span>
        <span class="ml-1.5 text-xs text-muted-foreground">Notify all personalities</span>
      </div>
    </button>

    <!-- Personality entries -->
    <button
      v-for="(p, i) in filteredPersonalities"
      :key="p.id"
      class="flex w-full items-center gap-2 px-3 py-2 text-left text-sm transition-colors"
      :class="selectedIndex === (showAll ? i + 1 : i) ? 'bg-accent text-accent-foreground' : 'text-popover-foreground hover:bg-muted'"
      @click="handleClick(showAll ? i + 1 : i)"
      @mousedown.prevent
    >
      <AvatarCircle :name="p.name" :color="p.avatar_color" size="sm" />
      <div class="min-w-0 flex-1">
        <span class="font-medium">{{ p.name }}</span>
        <span class="ml-1.5 text-xs text-muted-foreground">{{ p.model }}</span>
      </div>
    </button>
  </div>
</template>
