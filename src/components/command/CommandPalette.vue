<script setup lang="ts">
import { ref, watch } from "vue"
import { invoke } from "@tauri-apps/api/core"
import { useDebounceFn } from "@vueuse/core"
import {
  CommandDialog,
  CommandInput,
  CommandList,
  CommandGroup,
  CommandItem,
  CommandEmpty,
  CommandSeparator,
} from "@/components/ui/command"
import type { SearchResult } from "@/types/models"

const open = defineModel<boolean>("open", { default: false })

const emit = defineEmits<{
  new: []
  export: []
  delete: []
  settings: []
  navigate: [conversationId: string, messageId: string]
}>()

const props = defineProps<{
  isMac?: boolean
}>()

const query = ref("")
const searchResults = ref<SearchResult[]>([])
const isSearching = ref(false)

// Modifier key label
const mod = props.isMac !== false ? "Cmd" : "Ctrl"

// Debounced search
const debouncedSearch = useDebounceFn(async (q: string) => {
  if (q.length < 2) {
    searchResults.value = []
    isSearching.value = false
    return
  }
  isSearching.value = true
  try {
    const response = await invoke<string>("proxy_request", {
      path: `api/search?q=${encodeURIComponent(q)}`,
    })
    searchResults.value = JSON.parse(response)
  } catch (err) {
    console.error("Search error:", err)
    searchResults.value = []
  } finally {
    isSearching.value = false
  }
}, 300)

watch(query, (q) => {
  if (q.length >= 2) {
    isSearching.value = true
  }
  debouncedSearch(q)
})

// Reset state when dialog closes
watch(open, (isOpen) => {
  if (!isOpen) {
    query.value = ""
    searchResults.value = []
    isSearching.value = false
  }
})

function selectAction(action: string) {
  open.value = false
  switch (action) {
    case "new":
      emit("new")
      break
    case "export":
      emit("export")
      break
    case "delete":
      emit("delete")
      break
    case "settings":
      emit("settings")
      break
  }
}

function selectResult(result: SearchResult) {
  open.value = false
  emit("navigate", result.conversation_id, result.message_id)
}
</script>

<template>
  <CommandDialog v-model:open="open" title="Command Palette" description="Search or run a command">
    <CommandInput v-model="query" placeholder="Type a command or search..." />
    <CommandList>
      <CommandEmpty>
        <span v-if="isSearching">Searching...</span>
        <span v-else>No results found.</span>
      </CommandEmpty>

      <!-- Actions group -->
      <CommandGroup heading="Actions">
        <CommandItem value="new-conversation" @select="selectAction('new')">
          <span class="flex-1">New conversation</span>
          <span class="ml-auto text-xs text-muted-foreground">{{ mod }}+N</span>
        </CommandItem>
        <CommandItem value="export-conversation" @select="selectAction('export')">
          <span class="flex-1">Export conversation</span>
          <span class="ml-auto text-xs text-muted-foreground">{{ mod }}+E</span>
        </CommandItem>
        <CommandItem value="delete-conversation" @select="selectAction('delete')">
          <span class="flex-1 text-destructive">Delete conversation</span>
          <span class="ml-auto text-xs text-muted-foreground">{{ mod }}+Shift+Del</span>
        </CommandItem>
        <CommandItem value="open-settings" @select="selectAction('settings')">
          <span class="flex-1">Open Settings</span>
        </CommandItem>
      </CommandGroup>

      <!-- Search results group -->
      <template v-if="searchResults.length > 0">
        <CommandSeparator />
        <CommandGroup heading="Search Results">
          <CommandItem
            v-for="result in searchResults"
            :key="`${result.conversation_id}-${result.message_id}`"
            :value="`search-${result.conversation_id}-${result.message_id}`"
            @select="selectResult(result)"
          >
            <div class="flex flex-col gap-0.5 overflow-hidden">
              <span class="text-xs font-medium text-muted-foreground truncate">
                {{ result.conversation_title }}
              </span>
              <!-- eslint-disable-next-line vue/no-v-html -->
              <span class="text-sm truncate" v-html="result.snippet" />
            </div>
          </CommandItem>
        </CommandGroup>
      </template>
    </CommandList>
  </CommandDialog>
</template>
